# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""掃描 git 近期紀錄、壓制標記與規則檔大小，產出 panda-retro 週期體檢用的 JSON 線索。"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REVERT_SUBJECT = r"^(?:(?:(?:revert|chore|fix|hotfix|refactor|perf|ci|build|test|docs|style)(?:\([^)]*\))?!?:\s*)?revert(?![A-Za-z0-9_-])|(?:(?:revert|chore|fix|hotfix|refactor|perf|ci|build|test|docs|style)(?:\([^)]*\))?!?:\s*)?(?:回退|還原)(?=\s|[「『\"'`:：]|[0-9a-f]{7}|(?:上次|前次|先前)?的?(?:變更|改動|修改|調整|提交|commit)))"
FIX_RE = re.compile(r"^(?:fix|bugfix|hotfix)(?:\([^)]*\))?!?[:\s]|(?<![A-Za-z0-9_-])hotfix(?![A-Za-z0-9_-])|修[正復補]|" + REVERT_SUBJECT, re.I)
REVERT_RE = re.compile(REVERT_SUBJECT, re.I)
SUPPRESSION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("ts-ignore", re.compile(r"@ts-(?:ignore|expect-error|nocheck)\b")),
    ("eslint-disable", re.compile(r"eslint-disable(?:-next-line|-line)?\b")),
    ("biome-ignore", re.compile(r"biome-ignore\b")),
    ("noqa", re.compile(r"#\s*noqa\b")),
    ("rust-allow", re.compile(r"#\[allow\([^\]]+\)\]")),
    ("test-skip", re.compile(r"\b(?:it|test|describe)\.skip\s*\(|\bx(?:it|test|describe)\s*\(")),
    ("workaround", re.compile(r"\b(?:HACK|WORKAROUND|FIXME|XXX)\b")),
]
SKIP_PREFIXES = ("node_modules/", "vendor/", "dist/", "build/", ".git/", "target/", ".next/")
CODE_EXTS = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".py", ".go", ".rs",
    ".java", ".kt", ".swift", ".rb", ".php", ".cs", ".cpp", ".c", ".h", ".vue", ".svelte",
}
INSTRUCTION_FILES = (
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "CODING_STANDARDS.md",
    "CONSTRAINTS.md",
    "CONTRIBUTING.md",
    "GLOSSARY.md",
)


def run_git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), "-c", "core.quotepath=off", *args],
        capture_output=True,
        text=True,
        errors="replace",
    )
    if result.returncode != 0:
        raise SystemExit(f"git {args[0]} 失敗：{result.stderr.strip()}")
    return result.stdout


def parse_commits(repo: Path, days: int, max_commits: int) -> dict[str, Any]:
    raw = run_git(
        repo,
        "log",
        f"--since={days}.days",
        f"-n{max_commits}",
        "--name-only",
        "--format=@@@%H\t%ad\t%s",
        "--date=short",
    )
    commits: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for line in raw.splitlines():
        if line.startswith("@@@"):
            if current is not None:
                commits.append(current)
            parts = line[3:].split("\t", 2)
            current = {
                "sha": parts[0][:8],
                "date": parts[1] if len(parts) > 1 else "",
                "subject": parts[2] if len(parts) > 2 else "",
                "files": [],
            }
        elif line.strip() and current is not None:
            current["files"].append(line.strip())
    if current is not None:
        commits.append(current)

    reverts: list[dict[str, str]] = []
    fix_file_counts: Counter[str] = Counter()
    fix_examples: dict[str, list[str]] = defaultdict(list)

    for commit in commits:
        subj = commit["subject"]
        if REVERT_RE.search(subj):
            reverts.append({"sha": commit["sha"], "date": commit["date"], "subject": subj})
        if FIX_RE.search(subj):
            for path in commit["files"]:
                if path.startswith(SKIP_PREFIXES):
                    continue
                fix_file_counts[path] += 1
                if len(fix_examples[path]) < 5:
                    fix_examples[path].append(f"{commit['sha']} ({commit['date']}): {subj}")

    hotspots = [
        {"path": path, "fixCount": count, "commits": fix_examples[path]}
        for path, count in fix_file_counts.most_common(15)
        if count >= 2
    ]
    return {
        "commitsScanned": len(commits),
        "revertCommits": reverts[:15],
        "fixHotspots": hotspots,
    }


def scan_suppressions(repo: Path) -> dict[str, Any]:
    tracked = [
        p for p in run_git(repo, "ls-files", "-z").split("\0")
        if p and not p.startswith(SKIP_PREFIXES) and Path(p).suffix.lower() in CODE_EXTS
    ]
    counts: Counter[str] = Counter()
    samples: dict[str, list[str]] = defaultdict(list)
    for rel in tracked:
        full = repo / rel
        if not full.is_file() or full.stat().st_size > 512_000:
            continue
        try:
            lines = full.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lines, 1):
            for label, pattern in SUPPRESSION_PATTERNS:
                if pattern.search(line):
                    counts[label] += 1
                    if len(samples[label]) < 8:
                        samples[label].append(f"{rel}:{idx}: {line.strip()[:100]}")
    return {
        "counts": dict(counts.most_common()),
        "samples": dict(samples),
    }


def scan_instruction_files(repo: Path) -> list[dict[str, Any]]:
    candidates: list[Path] = []
    for name in INSTRUCTION_FILES:
        p = repo / name
        if p.is_file():
            candidates.append(p)
    for rules_dir in (repo / ".cursor" / "rules", repo / ".agents" / "rules"):
        if rules_dir.is_dir():
            for child in sorted(rules_dir.rglob("*")):
                if child.is_file() and child.suffix.lower() in {".md", ".mdc"}:
                    candidates.append(child)

    rows = []
    seen: set[Path] = set()
    for path in candidates:
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        text = path.read_text(encoding="utf-8", errors="replace")
        rows.append(
            {
                "path": path.relative_to(repo).as_posix(),
                "lines": len(text.splitlines()),
                "bytes": len(text.encode("utf-8")),
            }
        )
    return sorted(rows, key=lambda item: -item["lines"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True, help="git 專案路徑")
    parser.add_argument("--days", type=int, default=60, help="往回掃描天數（預設 60）")
    parser.add_argument("--max-commits", type=int, default=150, help="最多掃描 commit 數（預設 150）")
    args = parser.parse_args()

    repo = Path(run_git(args.repo, "rev-parse", "--show-toplevel").strip())
    payload = {
        "repo": str(repo),
        "windowDays": args.days,
        "gitHistory": parse_commits(repo, args.days, args.max_commits),
        "suppressions": scan_suppressions(repo),
        "instructionFiles": scan_instruction_files(repo),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
