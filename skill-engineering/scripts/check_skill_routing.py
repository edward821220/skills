# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""零 token 檢查 skills 目錄的 frontmatter、語意撞車（中英雙語 TF-IDF）與可選路由評測用例。"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

EN_STOP = {
    "a", "an", "and", "any", "are", "as", "at", "be", "before", "by", "for",
    "from", "in", "into", "is", "it", "its", "my", "need", "needs", "of", "on",
    "or", "our", "so", "that", "the", "them", "this", "to", "use", "want",
    "we", "when", "with", "you", "your", "help", "me", "i", "not", "do",
}
ZH_STOP_CHARS = set("的了是在有和與及或也都就才要會可把將被讓給用對從把於這那你我他它不沒無很更最只並而但若如果當時候使用請")
SHORT_TERMS = {"ui", "ux", "ci", "cd", "pr", "db", "qa", "ts", "js", "ai"}
EN_TOKEN_RE = re.compile(r"[a-z0-9]+")
ZH_SPAN_RE = re.compile(r"[\u4e00-\u9fff]+")


def parse_frontmatter(text: str) -> dict[str, str] | None:
    if not text.startswith("---"):
        return None
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None

    data: dict[str, str] = {}
    current_key: str | None = None
    block_lines: list[str] = []
    block_mode = False

    def flush() -> None:
        nonlocal current_key, block_lines, block_mode
        if current_key is not None and block_mode:
            data[current_key] = " ".join(line.strip() for line in block_lines if line.strip())
        current_key = None
        block_lines = []
        block_mode = False

    for line in lines[1:end_idx]:
        if block_mode:
            if line.startswith((" ", "\t")) or not line.strip():
                block_lines.append(line)
                continue
            flush()
        if ":" not in line or line.startswith((" ", "\t", "#")):
            continue
        key, raw_val = line.split(":", 1)
        key = key.strip()
        val = raw_val.strip()
        if val in {"|", ">", "|-", ">-"}:
            current_key = key
            block_mode = True
            block_lines = []
        else:
            if len(val) >= 2 and val[0] == val[-1] and val[0] in {'"', "'"}:
                val = val[1:-1]
            data[key] = val
    flush()
    return data


def stem_en(token: str) -> str:
    if len(token) > 10 and re.search(r"ifications?$", token):
        token = re.sub(r"ications?$", "i", token)
    for suf in ("ally", "ing", "ations", "ation", "ed", "es", "al"):
        if len(token) > len(suf) + 3 and token.endswith(suf):
            token = token[: -len(suf)]
            break
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        token = token[:-1]
    if len(token) > 4 and token.endswith("e"):
        token = token[:-1]
    return token


def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    lowered = text.lower()
    for match in EN_TOKEN_RE.findall(lowered):
        if (len(match) > 2 or match in SHORT_TERMS) and match not in EN_STOP:
            tokens.append("en:" + stem_en(match))
    for span in ZH_SPAN_RE.findall(text):
        cleaned = "".join(ch for ch in span if ch not in ZH_STOP_CHARS)
        if not cleaned:
            continue
        if len(cleaned) == 1:
            tokens.append("zh:" + cleaned)
        else:
            for i in range(len(cleaned) - 1):
                tokens.append("zh2:" + cleaned[i : i + 2])
            for i in range(len(cleaned) - 2):
                tokens.append("zh3:" + cleaned[i : i + 3])
    return tokens


def load_skills(skills_root: Path) -> list[dict[str, Any]]:
    skills: list[dict[str, Any]] = []
    for entry in sorted(skills_root.iterdir()):
        if not entry.is_dir() or entry.name.startswith("."):
            continue
        skill_md = entry / "SKILL.md"
        if not skill_md.is_file():
            continue
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        fm = parse_frontmatter(text)
        if fm is None:
            skills.append(
                {
                    "dir": entry.name,
                    "name": entry.name,
                    "description": "",
                    "manualOnly": False,
                    "error": "缺少有效的 YAML frontmatter",
                }
            )
            continue
        name = fm.get("name", "").strip() or entry.name
        desc = fm.get("description", "").strip()
        manual_only = fm.get("disable-model-invocation", "").strip().lower() == "true"
        skills.append(
            {
                "dir": entry.name,
                "name": name,
                "description": desc,
                "manualOnly": manual_only,
                "descLen": len(desc),
                "error": None if desc else "缺少 description 欄位",
            }
        )
    return skills


def build_vectors(skills: list[dict[str, Any]]) -> tuple[dict[str, dict[str, float]], dict[str, float]]:
    docs: dict[str, Counter[str]] = {}
    for s in skills:
        name_tokens = tokenize(s["name"].replace("-", " "))
        tokens = name_tokens * 2 + tokenize(s["description"])
        docs[s["name"]] = Counter(tokens)

    df: Counter[str] = Counter()
    for tf in docs.values():
        for term in tf:
            df[term] += 1

    total = max(len(docs), 1)
    idf = {term: math.log(1.0 + total / (1.0 + freq)) for term, freq in df.items()}
    vectors: dict[str, dict[str, float]] = {}
    for name, tf in docs.items():
        vectors[name] = {term: freq * idf[term] for term, freq in tf.items()}
    return vectors, idf


def cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(w * b.get(t, 0.0) for t, w in a.items())
    na = math.sqrt(sum(w * w for w in a.values()))
    nb = math.sqrt(sum(w * w for w in b.values()))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def rank_prompt(prompt: str, vectors: dict[str, dict[str, float]], idf: dict[str, float]) -> list[dict[str, Any]]:
    tf = Counter(tokenize(prompt))
    pv = {term: freq * idf.get(term, 1.0) for term, freq in tf.items()}
    ranked = [{"name": name, "score": round(cosine(pv, vec), 4)} for name, vec in vectors.items()]
    ranked.sort(key=lambda item: (-item["score"], item["name"]))
    return ranked


def run_eval_cases(
    cases_path: Path,
    vectors: dict[str, dict[str, float]],
    idf: dict[str, float],
    top_k: int,
) -> dict[str, Any]:
    raw = json.loads(cases_path.read_text(encoding="utf-8"))
    cases = raw if isinstance(raw, list) else raw.get("cases", [])
    failures: list[dict[str, Any]] = []
    passed = 0
    total = 0

    for item in cases:
        skill = item["skill"]
        if skill not in vectors:
            failures.append({"skill": skill, "type": "missing-skill", "detail": "目標 skill 不在自動觸發清單中"})
            continue
        for prompt in item.get("positive", []):
            total += 1
            ranked = rank_prompt(prompt, vectors, idf)
            top_names = [r["name"] for r in ranked[:top_k]]
            if skill in top_names:
                passed += 1
            else:
                failures.append(
                    {
                        "skill": skill,
                        "type": "positive-miss",
                        "prompt": prompt,
                        "top": ranked[:top_k],
                    }
                )
        for prompt in item.get("negative", []):
            total += 1
            ranked = rank_prompt(prompt, vectors, idf)
            if ranked and ranked[0]["name"] == skill:
                failures.append(
                    {
                        "skill": skill,
                        "type": "negative-top1",
                        "prompt": prompt,
                        "top": ranked[:top_k],
                    }
                )
            else:
                passed += 1
    return {"total": total, "passed": passed, "failures": failures}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills-root", type=Path, required=True, help="skills 根目錄路徑（例如 ~/.agents/skills）")
    parser.add_argument("--focus", action="append", default=[], help="只顯示指定 skill 的最近鄰居與撞車警示（可重複）")
    parser.add_argument("--include-manual", action="store_true", help="一併把 disable-model-invocation: true 的 skill 列入比對")
    parser.add_argument("--warn-threshold", type=float, default=0.45, help="撞車警告門檻（預設 0.45）")
    parser.add_argument("--error-threshold", type=float, default=0.70, help="撞車錯誤門檻（預設 0.70）")
    parser.add_argument("--eval-cases", type=Path, help="選填：正負例路由評測 JSON 檔")
    parser.add_argument("--top-k", type=int, default=3, help="正例評測要求進入前 K 名（預設 3）")
    args = parser.parse_args()

    skills_root = args.skills_root.expanduser().resolve()
    if not skills_root.is_dir():
        print(f"找不到 skills 目錄：{skills_root}", file=sys.stderr)
        return 2

    all_skills = load_skills(skills_root)
    metadata_issues = [
        {"dir": s["dir"], "name": s["name"], "issue": s["error"]}
        for s in all_skills
        if s["error"]
    ]
    for s in all_skills:
        if not s["error"] and s["descLen"] > 1024:
            metadata_issues.append(
                {"dir": s["dir"], "name": s["name"], "issue": f"description 長度 {s['descLen']} 超過 1024 字元"}
            )

    active = [s for s in all_skills if not s["error"] and (args.include_manual or not s["manualOnly"])]
    vectors, idf = build_vectors(active)
    names = sorted(vectors.keys())

    warnings: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            sim = round(cosine(vectors[a], vectors[b]), 4)
            if sim >= args.error_threshold:
                errors.append({"a": a, "b": b, "similarity": sim})
            elif sim >= args.warn_threshold:
                warnings.append({"a": a, "b": b, "similarity": sim})

    errors.sort(key=lambda x: -x["similarity"])
    warnings.sort(key=lambda x: -x["similarity"])

    focus_neighbors: dict[str, list[dict[str, Any]]] = {}
    for target in args.focus:
        if target not in vectors:
            focus_neighbors[target] = [{"note": "未出現在自動觸發清單（可能為手動觸發或名稱不存在）"}]
            continue
        sims = [
            {"name": other, "similarity": round(cosine(vectors[target], vectors[other]), 4)}
            for other in names
            if other != target
        ]
        sims.sort(key=lambda x: -x["similarity"])
        focus_neighbors[target] = sims[:5]

    eval_report = None
    if args.eval_cases:
        eval_report = run_eval_cases(args.eval_cases, vectors, idf, args.top_k)

    payload: dict[str, Any] = {
        "skillsRoot": str(skills_root),
        "totalSkills": len(all_skills),
        "autoInvocableChecked": len(active),
        "metadataIssues": metadata_issues,
        "collisionErrors": errors,
        "collisionWarnings": warnings,
    }
    if focus_neighbors:
        payload["focusNeighbors"] = focus_neighbors
    if eval_report is not None:
        payload["evalReport"] = eval_report

    print(json.dumps(payload, ensure_ascii=False, indent=2))
    focus_set = set(args.focus)
    relevant_errors = (
        [err for err in errors if err["a"] in focus_set or err["b"] in focus_set]
        if focus_set
        else errors
    )
    has_failure = bool(relevant_errors) or bool(eval_report and eval_report["failures"])
    return 1 if has_failure else 0


if __name__ == "__main__":
    raise SystemExit(main())
