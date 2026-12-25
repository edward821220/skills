# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""檢查 Markdown 提到的路徑與指令是否還存在，並列出文件之後改過的程式碼。輸出 JSON，結果是線索，不是結論。"""

import argparse
import json
import re
import subprocess
import sys
from fnmatch import fnmatch
from pathlib import Path, PurePosixPath

SKIP_PREFIXES = ("openspec/changes/", "node_modules/", "vendor/")
HISTORY = re.compile(r"(^|/)(changelog|history)\.mdx?$|(^|/)(plans?|archive|intent|adrs?|decisions)/|(^|/)\d{4}-\d{2}-\d{2}", re.I)
INLINE_CODE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
LINK = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
PATH_LIKE = re.compile(r"^[\w.@$()\[\]-]+(?:/[\w.@$()\[\]-]+)*/?$")
FILE_NAME = re.compile(r"\.(tsx?|jsx?|mjs|cjs|go|py|rs|swift|kt|java|rb|sh|sql|tf|proto|md|mdx|json|ya?ml|toml|css|html|svg|png)$")
RUN_SCRIPT = re.compile(r"\b(?:npm|pnpm|yarn|bun) run ([\w:.-]+)")
MAKE_INLINE = re.compile(r"`make ([a-zA-Z][\w.-]*\w)(?![\w*<{-])")
MAKE_IN_BLOCK = re.compile(r"^\s*(?:\$ )?make ([a-zA-Z][\w.-]*\w)(?![\w*<{-])")
MAKE_RULE = re.compile(r"^([^\s:#=][^:=#]*):(?!=)(.*)$", re.M)


def git(repo: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), "-c", "core.quotepath=off", *args], capture_output=True, text=True, errors="replace"
    )
    if check and result.returncode != 0:
        raise SystemExit(f"git {args[0]} 失敗：{result.stderr.strip()}")
    return result.stdout


def removed_paths(repo: Path) -> set[str]:
    removed = set()
    for line in git(repo, "log", "--diff-filter=DR", "--name-status", "--format=").splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            removed.add(parts[1])
    return removed


def commands(repo: Path, tracked: set[str]) -> tuple[set[str], set[str]]:
    scripts, targets = set(), set()
    for path in tracked:
        name = PurePosixPath(path).name
        file = repo / path
        if not file.is_file():
            continue
        if name == "package.json":
            try:
                scripts |= set(json.loads(file.read_text(encoding="utf-8")).get("scripts", {}))
            except (json.JSONDecodeError, AttributeError):
                print(f"略過無法解析的 {path}", file=sys.stderr)
        elif name in ("Makefile", "makefile", "GNUmakefile") or name.endswith(".mk"):
            text = file.read_text(encoding="utf-8", errors="replace").replace("\\\n", " ")
            for names, needs in MAKE_RULE.findall(text):
                targets |= set((needs if names.strip() == ".PHONY" else names).split())
    return scripts, targets


def has_target(name: str, targets: set[str]) -> bool:
    return name in targets or any("%" in t and fnmatch(name, t.replace("%", "*")) for t in targets)


def candidate(raw: str, is_link: bool) -> str | None:
    """取出看起來像專案內路徑的文字；不像就回傳 None。"""
    text = re.sub(r":\d+(?:[-:]\d+)?$", "", raw.split("#")[0].strip())
    if not text or "://" in raw or raw.startswith(("mailto:", "/", "~", "@", "-", "$")) or "..." in text:
        return None
    if not PATH_LIKE.match(text.replace("../", "").removeprefix("./")):
        return None
    if is_link or ("/" in text and (FILE_NAME.search(text) or text.endswith("/"))):
        return text
    return None


def resolve(doc: str, ref: str, tracked: set[str], folders: set[str]) -> str | None:
    """依文件所在目錄、專案根目錄、結尾相符的順序找對應路徑。"""
    for base in (PurePosixPath(doc).parent, PurePosixPath(".")):
        parts: list[str] = []
        for part in (base / ref).parts:
            if part == ".." and parts:
                parts.pop()
            elif part not in (".", ".."):
                parts.append(part)
        path = "/".join(parts)
        if path in tracked or path in folders:
            return path
    tail = "/" + ref.removeprefix("./").strip("/")
    return next((p for p in sorted(tracked | folders) if p.endswith(tail)), None)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True, help="git 專案路徑")
    parser.add_argument("docs", nargs="*", help="要檢查的文件或目錄，相對於專案根目錄；省略時檢查全部 Markdown，但略過計畫、ADR、CHANGELOG 等歷史文件")
    args = parser.parse_args()

    repo = Path(git(args.repo, "rev-parse", "--show-toplevel").strip())
    tracked = set(filter(None, git(repo, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split("\0")))
    tracked = {p for p in tracked if (repo / p).exists()}
    folders = {str(parent) for p in tracked for parent in PurePosixPath(p).parents if str(parent) != "."}

    wanted = [d.rstrip("/") for d in args.docs]
    for doc in wanted:
        if doc not in tracked and doc not in folders:
            print(f"找不到文件：{doc}", file=sys.stderr)
            return 2
    markdown = [p for p in tracked if p.endswith((".md", ".mdx"))]
    if wanted:
        docs = sorted(p for p in markdown if any(p == w or p.startswith(w + "/") for w in wanted))
        history = []
    else:
        current = [p for p in markdown if not p.startswith((".", *SKIP_PREFIXES))]
        history = [p for p in current if HISTORY.search(p)]
        docs = sorted(set(current) - set(history))
    removed = removed_paths(repo)
    scripts, targets = commands(repo, tracked)
    shallow = git(repo, "rev-parse", "--is-shallow-repository").strip() == "true"

    report = []
    for doc in docs:
        missing, bad_commands, refs = [], [], set()
        in_block = False
        for number, line in enumerate((repo / doc).read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if line.lstrip().startswith("```"):
                in_block = not in_block
            found = [(m, False) for m in INLINE_CODE.findall(line)] + [(m, True) for m in LINK.findall(line)]
            for raw, is_link in found:
                ref = candidate(raw, is_link)
                if not ref:
                    continue
                target = resolve(doc, ref, tracked, folders)
                if target:
                    if target != doc and not target.endswith((".md", ".mdx")):
                        refs.add(target)
                    continue
                clean = ref.removeprefix("./").strip("/")
                was_there = any(p == clean or p.endswith("/" + clean) or p.startswith(clean + "/") for p in removed)
                if was_there or is_link or str(PurePosixPath(clean).parent) in folders:
                    missing.append({"line": number, "ref": raw, "history": "曾經存在，已刪除或改名" if was_there else "沒有紀錄"})
            if scripts:
                bad_commands += [{"line": number, "command": f"run {s}"} for s in RUN_SCRIPT.findall(line) if s not in scripts]
            if targets:
                bad_commands += [{"line": number, "command": f"make {t}"} for t in (MAKE_IN_BLOCK if in_block else MAKE_INLINE).findall(line)
                                 if not has_target(t, targets)]
        commit = git(repo, "log", "-1", "--format=%H", "--", doc).strip()
        changed = []
        if commit and not shallow:
            for ref in sorted(refs):
                count = int(git(repo, "rev-list", "--count", f"{commit}..HEAD", "--", ref).strip())
                if count:
                    changed.append({"path": ref, "commits": count})
        entry = {"doc": doc, "missingPaths": missing, "missingCommands": bad_commands,
                 "codeChangedSince": sorted(changed, key=lambda c: -c["commits"])}
        if not commit or shallow:
            entry["codeChangedSince"] = None
            entry["note"] = "文件尚未提交，無法比對" if not commit else "淺層 clone，無法比對改動先後"
        if missing or bad_commands or changed or not commit or shallow:
            report.append(entry)

    print(json.dumps({"repo": str(repo), "docsChecked": len(docs), "historicalSkipped": len(history),
                      "docsWithHints": report}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
