# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""派工前檢核子代理任務單：以 YAML frontmatter 與固定結構做確定性驗證（零自然語言猜測）。

回歸測試：python3 -m unittest discover -s panda-standards/tests -v
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BASE_RULE_REL = "panda-standards/rules/子代理通用準則.md"
STRUCTURE_RULE_REL = "panda-standards/rules/結構標準.md"
TEST_RULE_REL = "panda-standards/rules/測試標準.md"
DONE_RULE_REL = "panda-standards/rules/完成標準.md"
FIX_REPRO_REL = "panda-fix/rules/重現與查因.md"
FIX_PERF_REL = "panda-fix/rules/效能問題.md"
REFACTOR_VERIFY_REL = "panda-refactor/rules/行為不變的驗證.md"
AUDIT_CRITERIA_REL = "panda-audit/rules/掃描與候選判準.md"
RESEARCH_CRITERIA_REL = "panda-research/rules/拆題與來源查證判準.md"

VALID_ROLES = ("worker", "reviewer", "scanner", "researcher", "verifier")
VALID_MODES = ("implement", "fix", "refactor", "mixed")
VALID_AXES = ("full", "spec", "standards")

SCALAR_KEYS = {"role", "mode", "axis", "base_rule"}
LIST_KEYS = {"mode_rules", "core_standards", "conditional_standards", "capability_skills"}

FORBIDDEN_WORKFLOW_SKILLS = {
    "panda",
    "panda-implement",
    "panda-fix",
    "panda-refactor",
    "panda-audit",
    "panda-research",
    "panda-trace",
    "panda-ship",
    "panda-docs",
    "panda-prototype",
    "panda-verify",
    "panda-retro",
    "panda-tutor",
    "clarify",
    "paseo-handoff",
    "paseo-committee",
    "paseo-advisor",
    "skill-engineering",
}

REQUIRED_WORKER_SENTENCES = (
    "不要自己刪除整個檔案，把可以刪的檔案列在回報，由 orchestrator 刪除。",
    "不要 commit，也不要改動分支或規格進度，由 orchestrator 處理。",
)
DELETION_FIXED_LINE = "移除所有引用，但不要自己刪除整個檔案，把可以刪的檔案列在回報，由 orchestrator 刪除。"

WORKER_SUBSTANTIVE_SECTIONS = ("目標", "開工前必讀", "要做的任務", "範圍", "驗收方式")

PLACEHOLDER_RE = re.compile(r"\{\{[A-Z][A-Z0-9_]*\}\}")
FENCE_OPEN_RE = re.compile(
    r"^[ ]*(?P<prefix>(?:>[ \t]*|(?:[-*+]|\d+[.)])[ \t]+)*)(?P<marker>`{3,}|~{3,})(?P<rest>.*)$"
)
EMPTY_WU_RE = re.compile(
    r"^(?:無|暫無|沒有|不適用|略|none|n/a|na|-|—)(?:[，,、].*)?$", re.IGNORECASE
)
MIXED_PREFIX_RE = re.compile(
    r"^(?:\[[ xX]\]\s+)?(?:\*\*)?(?:\d+(?:\.\d+)*\.?(?:\*\*)?\s+)?(?:\*\*)?[`]?"
    r"\[(fix|refactor)\][`]?(?:\*\*)?(.*)$",
    re.IGNORECASE,
)
MIXED_ANY_TAG_RE = re.compile(r"\[(fix|refactor)\]", re.IGNORECASE)


def match_fence_open(line: str) -> tuple[str, int, bool] | None:
    """檢查單行是否開啟 Markdown code fence，回傳 (char, len, in_blockquote)。"""
    m = FENCE_OPEN_RE.match(line)
    if not m:
        return None
    marker, rest = m.group("marker"), m.group("rest")
    # 若為反引號且同行後段再出現反引號，屬行內 code span（如 ```pnpm test```），非 fence
    if marker[0] == "`" and "`" in rest:
        return None
    return marker[0], len(marker), ">" in m.group("prefix")


def is_fence_close(line: str, fence_char: str, fence_len: int, in_quote: bool) -> bool:
    check = re.sub(r"^(?:[ ]*>[ \t]*)+", "", line) if in_quote else line
    stripped = check.strip()
    return bool(stripped) and len(stripped) >= fence_len and set(stripped) == {fence_char}


def is_blockquote_fence_ended(line: str, fence: tuple[str, int, bool]) -> bool:
    return fence[2] and not re.match(r"^[ ]*>", line)


def iter_fence_states(text: str) -> list[tuple[str, bool, bool]]:
    """逐行標記 Markdown code fence 狀態，回傳 (line, is_fence_delim, inside_fence)。"""
    result: list[tuple[str, bool, bool]] = []
    fence: tuple[str, int, bool] | None = None

    for line in text.splitlines():
        if fence is not None and is_blockquote_fence_ended(line, fence):
            fence = None
        if fence is None:
            opened = match_fence_open(line)
            if opened is not None:
                fence = opened
                result.append((line, True, True))
                continue
            result.append((line, False, False))
        else:
            if is_fence_close(line, *fence):
                fence = None
                result.append((line, True, True))
            else:
                result.append((line, False, True))
    return result


def strip_fenced_code(text: str) -> str:
    return "\n".join(line for line, _, in_fence in iter_fence_states(text) if not in_fence)


def find_closing_backticks(line: str, start: int, count: int) -> int:
    pos = start
    length = len(line)
    while pos < length:
        idx = line.find("`", pos)
        if idx == -1:
            return -1
        end = idx
        while end < length and line[end] == "`":
            end += 1
        if end - idx == count:
            return idx
        pos = end
    return -1


def strip_html_comments_outside_code(text: str) -> str:
    """由左到右單次掃描，移除 fenced code block 與行內反引號之外的 HTML 註解。"""
    out: list[str] = []
    comment_buf: list[str] = []
    fence: tuple[str, int, bool] | None = None
    in_comment = False

    for raw_line in text.splitlines(keepends=True):
        line = raw_line.rstrip("\r\n")
        eol = raw_line[len(line) :]

        if fence is not None and is_blockquote_fence_ended(line, fence):
            fence = None

        if fence is not None:
            out.append(raw_line)
            if is_fence_close(line, *fence):
                fence = None
            continue

        if not in_comment:
            opened = match_fence_open(line)
            if opened is not None:
                fence = opened
                out.append(raw_line)
                continue

        i = 0
        line_len = len(line)
        while i < line_len:
            if in_comment:
                close_pos = line.find("-->", i)
                if close_pos == -1:
                    comment_buf.append(line[i:])
                    break
                comment_buf.clear()
                in_comment = False
                i = close_pos + 3
                continue

            next_bt = line.find("`", i)
            next_cm = line.find("<!--", i)
            candidates = [p for p in (next_bt, next_cm) if p != -1]
            if not candidates:
                out.append(line[i:])
                break
            nxt = min(candidates)
            if nxt > i:
                out.append(line[i:nxt])
                i = nxt
                continue
            if nxt == next_bt:
                end = i
                while end < line_len and line[end] == "`":
                    end += 1
                run_len = end - i
                close_idx = find_closing_backticks(line, end, run_len)
                if close_idx != -1:
                    out.append(line[i : close_idx + run_len])
                    i = close_idx + run_len
                else:
                    out.append(line[i:end])
                    i = end
            else:
                in_comment = True
                comment_buf.append("<!--")
                i += 4

        if in_comment:
            comment_buf.append(eol)
        else:
            out.append(eol)

    if in_comment:
        out.extend(comment_buf)
    return "".join(out)


def strip_yaml_comment(raw: str) -> str:
    """移除引號外的 YAML 行尾註解（須前接空白或位於行首）。"""
    quote: str | None = None
    escaped = False
    for idx, ch in enumerate(raw):
        if escaped:
            escaped = False
            continue
        if quote == '"' and ch == "\\":
            escaped = True
            continue
        if quote:
            if ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
            continue
        if ch == "#" and (idx == 0 or raw[idx - 1].isspace()):
            return raw[:idx].rstrip()
    return raw.rstrip()


def unquote_scalar(raw: str, line_no: int) -> tuple[str | None, str | None]:
    text = strip_yaml_comment(raw).strip()
    if not text:
        return "", None
    if text[0] in ("'", '"'):
        quote = text[0]
        idx = 1
        chars: list[str] = []
        closed = False
        while idx < len(text):
            ch = text[idx]
            if quote == '"' and ch == "\\" and idx + 1 < len(text):
                nxt = text[idx + 1]
                chars.append(nxt if nxt in ('"', "\\") else "\\" + nxt)
                idx += 2
                continue
            if quote == "'" and ch == "'" and idx + 1 < len(text) and text[idx + 1] == "'":
                chars.append("'")
                idx += 2
                continue
            if ch == quote:
                closed = True
                idx += 1
                break
            chars.append(ch)
            idx += 1
        if not closed:
            return None, f"frontmatter 第 {line_no} 行引號未閉合：{raw.strip()}"
        if text[idx:].strip():
            return None, f"frontmatter 第 {line_no} 行引號結尾有多餘字元：{raw.strip()}"
        return "".join(chars), None
    return text, None


def split_inline_list(raw: str, line_no: int) -> tuple[list[str] | None, str | None]:
    inner = raw[1:-1].strip()
    if not inner:
        return [], None
    items: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    escaped = False

    for ch in inner:
        if escaped:
            buf.append(ch)
            escaped = False
            continue
        if quote == '"' and ch == "\\":
            buf.append(ch)
            escaped = True
            continue
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
            buf.append(ch)
            continue
        if ch == ",":
            token = "".join(buf).strip()
            if not token:
                return None, f"frontmatter 第 {line_no} 行行內陣列含空白項目。"
            val, err = unquote_scalar(token, line_no)
            if err:
                return None, err
            if not val:
                return None, f"frontmatter 第 {line_no} 行行內陣列含空白字串。"
            items.append(val)
            buf = []
            continue
        buf.append(ch)

    if quote:
        return None, f"frontmatter 第 {line_no} 行行內陣列引號未閉合。"
    token = "".join(buf).strip()
    if token:
        val, err = unquote_scalar(token, line_no)
        if err:
            return None, err
        if not val:
            return None, f"frontmatter 第 {line_no} 行行內陣列含空白字串。"
        items.append(val)
    return items, None


def parse_frontmatter(
    raw_text: str,
) -> tuple[dict[str, str | list[str] | None] | None, str, list[str]]:
    text = raw_text.lstrip("\ufeff")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text, ["任務單開頭缺少 YAML frontmatter（必須以獨立一行 `---` 起頭）。"]

    end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end_idx is None:
        return None, text, ["任務單缺少 YAML frontmatter 結尾 `---`。"]

    data: dict[str, str | list[str] | None] = {}
    errors: list[str] = []
    current_list_key: str | None = None
    current_list_indent: int | None = None

    idx = 1
    while idx < end_idx:
        line_no = idx + 1
        line = lines[idx]
        idx += 1

        if "\t" in line:
            errors.append(f"frontmatter 第 {line_no} 行不可使用 Tab 縮排，請改用空白。")
            continue
        stripped = strip_yaml_comment(line).strip()
        if not stripped:
            continue

        item_match = re.match(r"^([ ]*)-(?:[ ]+(.*)|)$", line)
        if item_match:
            indent = len(item_match.group(1))
            raw_item = item_match.group(2) or ""
            if current_list_key is None:
                errors.append(f"frontmatter 第 {line_no} 行出現無所屬欄位的陣列項目。")
                continue
            if current_list_indent is None:
                current_list_indent = indent
            elif indent != current_list_indent:
                errors.append(
                    f"frontmatter 第 {line_no} 行陣列縮排不一致（預期 {current_list_indent} 格空白，實際 {indent} 格）。"
                )
                continue
            val, err = unquote_scalar(raw_item, line_no)
            if err:
                errors.append(err)
                continue
            if not val:
                errors.append(f"frontmatter 第 {line_no} 行陣列項目不可空白。")
                continue
            existing = data[current_list_key]
            if existing is None:
                data[current_list_key] = [val]
            elif isinstance(existing, list):
                existing.append(val)
            continue

        key_match = re.match(r"^([a-z][a-z0-9_]*)[ ]*:(?:[ ]+(.*)|[ ]*)$", line)
        if not key_match:
            errors.append(f"frontmatter 第 {line_no} 行語法不合法：{stripped}")
            current_list_key = None
            current_list_indent = None
            continue

        key = key_match.group(1)
        raw_val = strip_yaml_comment(key_match.group(2) or "").strip()
        if key in data:
            errors.append(f"frontmatter 第 {line_no} 行重複定義欄位：`{key}`。")
            current_list_key = None
            current_list_indent = None
            continue

        if raw_val == "":
            data[key] = None
            current_list_key = key if key in LIST_KEYS else None
            current_list_indent = None
            continue

        current_list_key = None
        current_list_indent = None

        if raw_val.startswith("["):
            combined = raw_val
            while not combined.endswith("]") and idx < end_idx:
                next_line = lines[idx]
                if re.match(r"^[a-z][a-z0-9_]*[ ]*:", next_line):
                    break
                if "\t" in next_line:
                    errors.append(f"frontmatter 第 {idx + 1} 行不可使用 Tab 縮排，請改用空白。")
                    idx += 1
                    continue
                part = strip_yaml_comment(next_line).strip()
                idx += 1
                if part:
                    combined += " " + part
            if not combined.endswith("]"):
                errors.append(f"frontmatter 第 {line_no} 行行內陣列缺少結尾 `]`。")
                continue
            parsed_list, err = split_inline_list(combined, line_no)
            if err:
                errors.append(err)
                continue
            data[key] = parsed_list
            continue

        val, err = unquote_scalar(raw_val, line_no)
        if err:
            errors.append(err)
            continue
        data[key] = val

    body = "\n".join(lines[end_idx + 1 :])
    return data, body, errors


def is_absolute_path(value: str) -> bool:
    return value.startswith("/") or bool(re.match(r"^[A-Za-z]:[\\/]", value))


def is_forbidden_skill_name(name: str) -> bool:
    lowered = name.lower()
    return (
        lowered in FORBIDDEN_WORKFLOW_SKILLS
        or lowered == "openspec"
        or lowered.startswith("openspec-")
    )


def validate_frontmatter_path(field: str, raw_val: str) -> tuple[Path | None, str | None]:
    if not raw_val or not raw_val.strip():
        return None, f"frontmatter `{field}` 含有空白路徑。"
    if not is_absolute_path(raw_val):
        return (
            None,
            f"frontmatter `{field}` 必須使用完整絕對路徑，不可填相對路徑或裸檔名：{raw_val}",
        )
    path = Path(raw_val)
    try:
        resolved = path.resolve()
    except OSError:
        resolved = path

    if resolved.name.lower() == "skill.md" and is_forbidden_skill_name(resolved.parent.name):
        return (
            None,
            f"frontmatter `{field}` 不可放流程類 skill（{resolved.parent.name}/SKILL.md）；請改附該流程 rules/ 底下對應的方法論規則檔。",
        )
    if is_forbidden_skill_name(resolved.name) and (
        resolved.is_dir() or raw_val.rstrip("/\\").lower().endswith(resolved.name.lower())
    ):
        return (
            None,
            f"frontmatter `{field}` 不可放流程類 skill 目錄（{raw_val}）；請改附該流程 rules/ 底下對應的方法論規則檔。",
        )
    if not path.exists():
        return None, f"frontmatter `{field}` 指定的檔案不存在：{raw_val}"
    if not path.is_file():
        return None, f"frontmatter `{field}` 必須指向檔案，不可指向目錄：{raw_val}"
    return resolved, None


def schema_for(role: str, axis: str) -> tuple[set[str], set[str]]:
    if role == "worker":
        return {
            "role",
            "mode",
            "base_rule",
            "mode_rules",
            "core_standards",
            "conditional_standards",
            "capability_skills",
        }, set()
    if role == "reviewer":
        req = {
            "role",
            "axis",
            "base_rule",
            "mode_rules",
            "core_standards",
            "conditional_standards",
            "capability_skills",
        }
        return (req, {"mode"}) if axis == "spec" else (req | {"mode"}, set())
    if role in ("scanner", "researcher"):
        return {"role", "base_rule", "core_standards"}, {
            "conditional_standards",
            "capability_skills",
        }
    return {"role", "base_rule"}, {"core_standards", "conditional_standards", "capability_skills"}


def expected_rules_for(
    role: str, mode: str | None, axis: str, perf: bool
) -> tuple[list[str], list[str]]:
    core: list[str] = []
    mode_rules: list[str] = []

    if role == "worker":
        core = [STRUCTURE_RULE_REL, TEST_RULE_REL, DONE_RULE_REL]
    elif role == "reviewer":
        if axis == "spec":
            return [DONE_RULE_REL], []
        core = [STRUCTURE_RULE_REL, TEST_RULE_REL, DONE_RULE_REL]
    elif role == "scanner":
        return [AUDIT_CRITERIA_REL, STRUCTURE_RULE_REL], []
    elif role == "researcher":
        return [RESEARCH_CRITERIA_REL], []
    elif role == "verifier":
        return [], []

    if mode == "fix":
        mode_rules.append(FIX_REPRO_REL)
    elif mode == "refactor":
        mode_rules.append(REFACTOR_VERIFY_REL)
    elif mode == "mixed":
        mode_rules.extend([FIX_REPRO_REL, REFACTOR_VERIFY_REL])
    if perf and mode in ("fix", "mixed"):
        mode_rules.append(FIX_PERF_REL)
    return core, mode_rules


def normalize_heading(raw_title: str) -> str:
    return re.sub(r"[（(][^）)]*[）)]\s*$", "", raw_title.strip()).strip()


def extract_sections(body: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    current: str | None = None
    buf: list[str] = []
    for line, _, in_fence in iter_fence_states(body):
        if not in_fence:
            match = re.match(r"^##\s+(.+?)\s*$", line)
            if match:
                if current is not None:
                    sections[current] = "\n".join(buf).strip("\n")
                current = normalize_heading(match.group(1))
                buf = []
                continue
        if current is not None:
            buf.append(line)
    if current is not None:
        sections[current] = "\n".join(buf).strip("\n")
    return sections


def parse_bullets(section_text: str) -> dict[str, str]:
    bullets: dict[str, str] = {}
    current_key: str | None = None
    values: list[str] = []
    top_indent: int | None = None
    for line, _, in_fence in iter_fence_states(section_text):
        stripped = line.strip()
        indent = len(line) - len(line.lstrip(" "))
        is_bullet_line = bool(re.match(r"^[ ]{0,3}[-*][ \t]+", line))
        if not in_fence:
            match = re.match(r"^[ ]{0,3}[-*][ \t]+([^：\n:]+?)[ \t]*[：:][ \t]*(.*)$", line)
            if match and (top_indent is None or indent <= top_indent + 1):
                top_indent = indent if top_indent is None else min(top_indent, indent)
                if current_key is not None:
                    bullets[current_key] = "\n".join(values).strip()
                raw_key = match.group(1).strip()
                current_key = normalize_heading(raw_key.strip("*").strip()).strip("*").strip()
                first_val = match.group(2).strip()
                if raw_key.count("**") % 2 == 1:
                    first_val = re.sub(r"^\*\*", "", first_val).strip()
                elif raw_key.replace("**", "").count("*") % 2 == 1:
                    first_val = re.sub(r"^\*", "", first_val).strip()
                values = [first_val] if first_val else []
                continue
        if current_key is not None:
            if in_fence:
                values.append(line)
            elif stripped == "":
                continue
            elif (
                (line.startswith("\t") or indent > (top_indent or 0))
                and not (is_bullet_line and top_indent is not None and indent <= top_indent + 1)
            ):
                values.append(stripped)
            else:
                bullets[current_key] = "\n".join(values).strip()
                current_key = None
                values = []
                if not is_bullet_line:
                    top_indent = None
    if current_key is not None:
        bullets[current_key] = "\n".join(values).strip()
    return bullets


def is_single_line_wu(line: str) -> bool:
    single = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", line.strip()).strip()
    single = single.strip("`*_ ").strip()
    if not single or PLACEHOLDER_RE.fullmatch(single):
        return True
    if (single.startswith("（") and single.endswith("）")) or (
        single.startswith("(") and single.endswith(")")
    ):
        single = single[1:-1].strip()
    single = re.sub(r"[（(][^）)]*[）)]\s*[。！？.!;；]*$", "", single).strip()
    single = single.rstrip("。！？.!;；").strip()
    return not single or bool(EMPTY_WU_RE.fullmatch(single))


def is_empty_or_wu(value: str) -> bool:
    lines = [ln.strip() for ln in value.splitlines() if ln.strip()]
    if not lines:
        return True
    return all(is_single_line_wu(ln) for ln in lines)


def check_mixed_items(tasks_section: str) -> list[str]:
    clean = strip_fenced_code(tasks_section)
    # 收集最外層清單項（容許 0–3 格縮排與 - / * / + / 1. / 1)），並把附屬縮排子項與緊鄰續行併入同一單元檢查
    units: list[tuple[str, list[str]]] = []
    top_indent: int | None = None
    active_unit = False
    prev_blank = True
    item_re = re.compile(r"^([ ]*)(?:[-*+]|\d+[.)])[ \t]+(.*)$")
    thematic_re = re.compile(r"^[ ]{0,3}(?:(?:-[ \t]*){3,}|(?:\*[ \t]*){3,}|(?:_[ \t]*){3,})$")

    for line in clean.splitlines():
        if not line.strip():
            prev_blank = True
            continue
        if re.match(r"^#{3,6}\s+", line) or thematic_re.match(line):
            top_indent = None
            active_unit = False
            prev_blank = True
            continue
        m = item_re.match(line)
        if m:
            indent = len(m.group(1))
            prev_blank = False
            if indent <= 3 and (top_indent is None or indent <= top_indent + 1):
                top_indent = indent if top_indent is None else min(top_indent, indent)
                active_unit = True
                units.append((m.group(2).strip(), []))
                continue
            if active_unit:
                units[-1][1].append(m.group(2).strip())
        elif active_unit and (
            line.startswith((" ", "\t"))
            or (not prev_blank and not line.lstrip().startswith(">"))
        ):
            units[-1][1].append(line.strip())
            prev_blank = False
        else:
            top_indent = None
            active_unit = False
            prev_blank = False

    if not units:
        return [
            "mixed 模式的「## 要做的任務」必須以清單條列任務，每條以 `[fix]` 或 `[refactor]` 開頭。"
        ]

    tags: set[str] = set()
    for head_text, sub_lines in units:
        match = MIXED_PREFIX_RE.match(head_text)
        if not match:
            return [
                "mixed 模式的「## 要做的任務」每條頂層清單項開頭都必須標明 `[fix]` 或 `[refactor]`（例如 `- [fix] 修登入`）。"
            ]
        primary_tag = match.group(1).lower()
        rest_head = match.group(2).strip()
        if not rest_head and not sub_lines:
            return [
                "mixed 模式的任務項目不可只有 `[fix]` 或 `[refactor]` 標籤而沒有任務內容。"
            ]
        other_tag = "refactor" if primary_tag == "fix" else "fix"
        combined_rest = "\n".join([rest_head, *sub_lines])
        found_tags = {t.lower() for t in MIXED_ANY_TAG_RE.findall(combined_rest)}
        if other_tag in found_tags:
            return [
                "mixed 模式的單一任務項目（含縮排子項）不可同時混寫 `[fix]` 與 `[refactor]`，請拆成獨立項目。"
            ]
        tags.add(primary_tag)

    if tags != {"fix", "refactor"}:
        return [
            "mixed 模式的「## 要做的任務」必須同時包含至少一項 `[fix]` 與一項 `[refactor]`。"
        ]
    return []


def check_brief(
    brief_path: Path,
    role: str,
    mode: str | None,
    axis: str,
    perf: bool,
    skills_root: Path,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    verified_rules: list[str] = []
    raw_text = brief_path.read_text(encoding="utf-8")

    # 1. 全文（移除程式碼區塊外的 HTML 註解後，含 frontmatter 與 code block）不得殘留 {{PLACEHOLDER}}
    clean_all = strip_html_comments_outside_code(raw_text)
    leftovers = sorted(set(PLACEHOLDER_RE.findall(clean_all)))
    if leftovers:
        errors.append(f"任務單殘留未替換的填位符號：{', '.join(leftovers)}")

    # 2. 解析 YAML frontmatter
    fm, body_raw, fm_errors = parse_frontmatter(raw_text)
    errors.extend(fm_errors)
    if fm is None:
        return errors, verified_rules

    # 3. 核對 frontmatter 欄位白名單、必填項與型別
    req_keys, opt_keys = schema_for(role, axis)
    allowed_keys = req_keys | opt_keys
    for unknown in sorted(set(fm) - allowed_keys):
        errors.append(f"frontmatter 出現不屬於 {role} 角色的欄位：`{unknown}`。")
    for missing in sorted(req_keys - set(fm)):
        errors.append(f"frontmatter 缺少必填欄位：`{missing}`。")

    for key, val in fm.items():
        if key not in allowed_keys:
            continue
        if key in SCALAR_KEYS:
            if not isinstance(val, str) or not val.strip():
                errors.append(f"frontmatter 純量欄位 `{key}` 必須填寫非空字串。")
        elif key in LIST_KEYS:
            if not isinstance(val, list):
                errors.append(
                    f"frontmatter 陣列欄位 `{key}` 必須使用 YAML 清單格式（沒有項目時請寫 `[]`）。"
                )

    # 4. 核對 role / mode / axis 與 CLI 參數一致
    fm_role = fm.get("role")
    if isinstance(fm_role, str) and fm_role != role:
        errors.append(f"frontmatter `role` 為 `{fm_role}`，與 --role {role} 不符。")

    fm_axis = fm.get("axis")
    if role == "reviewer" and isinstance(fm_axis, str):
        if fm_axis not in VALID_AXES:
            errors.append(f"frontmatter `axis` 為不合法值 `{fm_axis}`（須為 full、spec 或 standards）。")
        elif fm_axis != axis:
            errors.append(f"frontmatter `axis` 為 `{fm_axis}`，與 --axis {axis} 不符。")

    fm_mode = fm.get("mode")
    if isinstance(fm_mode, str):
        if fm_mode not in VALID_MODES:
            errors.append(
                f"frontmatter `mode` 為不合法值 `{fm_mode}`（須為 implement、fix、refactor 或 mixed）。"
            )
        elif mode and fm_mode != mode:
            errors.append(f"frontmatter `mode` 為 `{fm_mode}`，與 --mode {mode} 不符。")

    # 5. 逐項驗證 frontmatter 全部路徑欄位（絕對路徑、檔案存在、非流程類 skill）
    resolved_lists: dict[str, set[Path]] = {k: set() for k in LIST_KEYS}
    base_val = fm.get("base_rule")
    base_target = (skills_root / BASE_RULE_REL).resolve()
    if isinstance(base_val, str) and base_val.strip():
        resolved_base, err = validate_frontmatter_path("base_rule", base_val)
        if err:
            errors.append(err)
        elif resolved_base != base_target:
            errors.append(f"frontmatter `base_rule` 必須指向子代理通用準則：{base_target}")
        else:
            verified_rules.append(BASE_RULE_REL)

    for key in sorted(LIST_KEYS):
        raw_list = fm.get(key)
        if not isinstance(raw_list, list):
            continue
        for item in raw_list:
            resolved_p, err = validate_frontmatter_path(key, item)
            if err:
                errors.append(err)
            elif resolved_p is not None:
                resolved_lists[key].add(resolved_p)

    # 6. 核對角色 × 模式 × 審查軸 × --perf 必附規則矩陣與隔離性
    expected_core, expected_mode = expected_rules_for(role, mode, axis, perf)
    for rel in expected_core:
        target = (skills_root / rel).resolve()
        if target not in resolved_lists["core_standards"]:
            errors.append(f"frontmatter `core_standards` 缺少必附規則（{rel}），請補上：{target}")
        else:
            verified_rules.append(rel)
    for rel in expected_mode:
        target = (skills_root / rel).resolve()
        if target not in resolved_lists["mode_rules"]:
            errors.append(f"frontmatter `mode_rules` 缺少必附規則（{rel}），請補上：{target}")
        else:
            verified_rules.append(rel)

    if role == "reviewer" and axis == "spec":
        done_target = (skills_root / DONE_RULE_REL).resolve()
        extra_core = resolved_lists["core_standards"] - {done_target}
        if extra_core:
            names = "、".join(sorted(p.name for p in extra_core))
            errors.append(f"規格軸（axis: spec）的 `core_standards` 只可放完成標準.md，不可夾帶：{names}。")
        if isinstance(fm.get("mode_rules"), list) and fm["mode_rules"]:
            errors.append("規格軸（axis: spec）的 `mode_rules` 必須為 `[]`。")
        if isinstance(fm.get("conditional_standards"), list) and fm["conditional_standards"]:
            errors.append("規格軸（axis: spec）的 `conditional_standards` 必須為 `[]`。")
        for cap_p in resolved_lists["capability_skills"]:
            if cap_p.parent.name == "rules" and cap_p.is_relative_to(skills_root):
                errors.append(f"規格軸（axis: spec）的 `capability_skills` 不可夾帶標準規則檔：{cap_p.name}。")
    elif role in ("worker", "reviewer") and mode is not None:
        if mode == "implement" and isinstance(fm.get("mode_rules"), list) and fm["mode_rules"]:
            errors.append("implement 模式的 `mode_rules` 必須為 `[]`（若屬 fix／refactor 請改對應 mode）。")
        elif mode == "refactor":
            for wrong_rel in (FIX_REPRO_REL, FIX_PERF_REL):
                if (skills_root / wrong_rel).resolve() in resolved_lists["mode_rules"]:
                    errors.append(f"refactor 模式的 `mode_rules` 不可夾帶 {wrong_rel}。")
        elif mode == "fix":
            if (skills_root / REFACTOR_VERIFY_REL).resolve() in resolved_lists["mode_rules"]:
                errors.append(f"fix 模式的 `mode_rules` 不可夾帶 {REFACTOR_VERIFY_REL}。")

    # 7. 正文結構與固定邊界句檢核
    body_clean = strip_html_comments_outside_code(body_raw)
    body_no_fences = strip_fenced_code(body_clean)
    sections = extract_sections(body_clean)

    if role == "worker":
        for sec in WORKER_SUBSTANTIVE_SECTIONS:
            if sec not in sections:
                errors.append(f"worker 任務單缺少必要章節：「## {sec}」。")
            elif is_empty_or_wu(sections[sec]):
                errors.append(f"worker 任務單的「## {sec}」不可空白或填「無」。")

        if not sections.get("啟動、驗證與環境注意", "").strip():
            errors.append("worker 任務單缺少「## 啟動、驗證與環境注意」區塊（沒有請明確填「無」）。")

        if "開工前必讀" in sections:
            bullets = parse_bullets(sections["開工前必讀"])
            if is_empty_or_wu(bullets.get("任務依據", "")):
                errors.append("worker 任務單的「## 開工前必讀」缺少有效「任務依據」（不可空白或填「無」）。")
            if not bullets.get("專案規範", "").strip():
                errors.append("worker 任務單的「## 開工前必讀」缺少「專案規範」（沒有請明確填「無」）。")

        if "範圍" in sections:
            scope_bullets = parse_bullets(sections["範圍"])
            if is_empty_or_wu(scope_bullets.get("可以改", "")):
                errors.append("worker 任務單的「## 範圍」缺少有效「可以改」（不可空白或填「無」）。")
            if not scope_bullets.get("不能動", "").strip():
                errors.append("worker 任務單的「## 範圍」缺少「不能動」（沒有請明確填「無」）。")

        if "要刪除的舊碼" in sections:
            del_rest = (
                sections["要刪除的舊碼"]
                .replace(DELETION_FIXED_LINE, "")
                .replace(REQUIRED_WORKER_SENTENCES[0], "")
            )
            del_lines = [
                re.sub(r"^(?:[-*+]|\d+[.)])[ \t]*", "", ln.strip()).strip()
                for ln in del_rest.splitlines()
            ]
            if not any(del_lines):
                errors.append("worker 任務單的「## 要刪除的舊碼」不可留白（沒有要刪的舊碼請明確填「無」）。")

        for sentence in REQUIRED_WORKER_SENTENCES:
            if sentence not in body_no_fences:
                errors.append(f"worker 任務單必須原樣保留樣板固定邊界句：「{sentence}」")

        if mode == "mixed" and "要做的任務" in sections and not is_empty_or_wu(sections["要做的任務"]):
            errors.extend(check_mixed_items(sections["要做的任務"]))

    elif role == "reviewer":
        if "審查材料" not in sections:
            errors.append("reviewer 任務單缺少必要章節：「## 審查材料」。")
        else:
            bullets = parse_bullets(sections["審查材料"])
            for field in ("任務依據", "比對基準"):
                if is_empty_or_wu(bullets.get(field, "")):
                    errors.append(f"reviewer 任務單的「## 審查材料」缺少有效「{field}」（不可空白或填「無」）。")
            for field in ("專案規範", "啟動、驗證與環境注意"):
                if not bullets.get(field, "").strip():
                    errors.append(
                        f"reviewer 任務單的「## 審查材料」缺少「{field}」（沒有請明確填「無」）。"
                    )

    return errors, verified_rules


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path, help="要檢核的子代理任務單 Markdown 路徑")
    parser.add_argument("--role", required=True, choices=VALID_ROLES, help="子代理角色")
    parser.add_argument(
        "--mode",
        choices=VALID_MODES,
        help="任務模式（worker 必填；reviewer 非 spec 軸時必填）",
    )
    parser.add_argument(
        "--axis",
        default="full",
        choices=VALID_AXES,
        help="reviewer 審查軸（預設 full；雙軸隔離僅規格軸傳 spec）",
    )
    parser.add_argument(
        "--perf",
        action="store_true",
        help="fix／mixed 屬效能或吃資源問題時加上，強制檢查效能問題.md",
    )
    parser.add_argument(
        "--skills-root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="skills 根目錄（預設由本腳本位置自動推導）",
    )
    parser.add_argument("--json", action="store_true", help="以 JSON 格式輸出檢核結果")
    args = parser.parse_args()

    if args.role == "worker" and not args.mode:
        parser.error("--role worker 時必須指定 --mode（implement|fix|refactor|mixed）")
    if args.role == "reviewer" and args.axis != "spec" and not args.mode:
        parser.error("--role reviewer（非 --axis spec）時必須指定 --mode")
    if args.role != "reviewer" and args.axis != "full":
        parser.error("--axis 僅適用於 --role reviewer")
    if args.perf and args.mode not in ("fix", "mixed"):
        parser.error("--perf 僅適用於 --mode fix 或 --mode mixed")
    if args.perf and args.role == "reviewer" and args.axis == "spec":
        parser.error("--axis spec 時不可搭配 --perf")
    if not args.brief.exists():
        print(f"找不到任務單檔案：{args.brief}", file=sys.stderr)
        return 2
    if not args.brief.is_file():
        print(f"任務單路徑不是一般檔案：{args.brief}", file=sys.stderr)
        return 2

    skills_root = args.skills_root.resolve()
    try:
        errors, verified_rules = check_brief(
            brief_path=args.brief,
            role=args.role,
            mode=args.mode,
            axis=args.axis,
            perf=args.perf,
            skills_root=skills_root,
        )
    except (UnicodeDecodeError, OSError) as exc:
        print(f"無法以 UTF-8 讀取任務單（{args.brief}）：{exc}", file=sys.stderr)
        return 2

    payload = {
        "ok": not errors,
        "brief": str(args.brief),
        "role": args.role,
        "mode": args.mode,
        "axis": args.axis if args.role == "reviewer" else None,
        "verifiedRules": verified_rules,
        "errors": errors,
    }

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    elif errors:
        print(f"FAIL: {args.brief}（共 {len(errors)} 項缺漏）", file=sys.stderr)
        for idx, err in enumerate(errors, 1):
            print(f"  {idx}. {err}", file=sys.stderr)
    else:
        mode_tag = f" / mode={args.mode}" if args.mode else ""
        axis_tag = f" / axis={args.axis}" if args.role == "reviewer" else ""
        print(
            f"OK: {args.brief}（role={args.role}{mode_tag}{axis_tag}，已核對 {len(verified_rules)} 份必附規則）"
        )

    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
