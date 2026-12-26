"""check_task_brief.py 完整表驅動回歸測試（涵蓋全角色、全模式、全審查軸、全流程類清單、YAML 邊界與搬移可攜性）。"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILLS_ROOT = Path(__file__).resolve().parents[2]
CHECK_SCRIPT = SKILLS_ROOT / "panda-standards/scripts/check_task_brief.py"

WORKER_EX = SKILLS_ROOT / "panda-standards/templates/worker-task.example.md"
REVIEWER_EX = SKILLS_ROOT / "panda-standards/templates/reviewer-task.example.md"
SCANNER_EX = SKILLS_ROOT / "panda-audit/templates/scanner-task.example.md"
RESEARCHER_EX = SKILLS_ROOT / "panda-research/templates/researcher-task.example.md"

WORKER_SKEL = SKILLS_ROOT / "panda-standards/templates/worker-task.md"
REVIEWER_SKEL = SKILLS_ROOT / "panda-standards/templates/reviewer-task.md"
SCANNER_SKEL = SKILLS_ROOT / "panda-audit/templates/scanner-task.md"
RESEARCHER_SKEL = SKILLS_ROOT / "panda-research/templates/researcher-task.md"

EXAMPLE_HARDCODED_ROOT = "/Users/edward/.agents/skills"
S = str(SKILLS_ROOT)

BASE = f"{S}/panda-standards/rules/子代理通用準則.md"
STRUCT = f"{S}/panda-standards/rules/結構標準.md"
TEST = f"{S}/panda-standards/rules/測試標準.md"
DONE = f"{S}/panda-standards/rules/完成標準.md"
SEC = f"{S}/panda-standards/rules/安全標準.md"
REPRO = f"{S}/panda-fix/rules/重現與查因.md"
PERF = f"{S}/panda-fix/rules/效能問題.md"
REFAC = f"{S}/panda-refactor/rules/行為不變的驗證.md"
AUDIT_CRIT = f"{S}/panda-audit/rules/掃描與候選判準.md"
RESEARCH_CRIT = f"{S}/panda-research/rules/拆題與來源查證判準.md"
BROWSER_SKILL = f"{S}/agent-browser/SKILL.md"

# 依子代理通用準則 Rule 5 手寫完整流程類清單（獨立於腳本來源）
EXPECTED_FORBIDDEN_WORKFLOW_SKILLS = (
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
    "openspec",
    "openspec-apply-change",
    "paseo-handoff",
    "paseo-committee",
    "paseo-advisor",
    "skill-engineering",
)


def rewrite_root(text: str) -> str:
    return text.replace(EXAMPLE_HARDCODED_ROOT, S)


def render_yaml_list(name: str, items: list[str]) -> str:
    if not items:
        return f"{name}: []"
    joined = "\n".join(f"  - {item}" for item in items)
    return f"{name}:\n{joined}"


def make_worker(
    mode: str = "implement",
    base_rule: str = BASE,
    mode_rules: list[str] | None = None,
    core_standards: list[str] | None = None,
    conditional_standards: list[str] | None = None,
    capability_skills: list[str] | None = None,
    tasks: str = "- 1.1 建立元件",
    goal: str = "補齊交卷功能。",
    context: str = "`openspec/changes/x/spec.md`",
    guide: str = "`AGENTS.md`",
    deletions: str = "無",
    scope: str = "- 可以改：`src/a.ts`\n- 不能動：`src/b.ts`\n- 需要改變既有約定行為時停下來回報。",
    run_env: str = "無",
    acceptance: str = "- `pnpm test` 通過",
    delete_sentence: str = "移除所有引用，但不要自己刪除整個檔案，把可以刪的檔案列在回報，由 orchestrator 刪除。",
    commit_sentence: str = "不要 commit，也不要改動分支或規格進度，由 orchestrator 處理。",
) -> str:
    if mode_rules is None:
        mode_rules = []
    if core_standards is None:
        core_standards = [STRUCT, TEST, DONE]
    if conditional_standards is None:
        conditional_standards = []
    if capability_skills is None:
        capability_skills = []
    return "\n".join(
        [
            "---",
            "role: worker",
            f"mode: {mode}",
            f"base_rule: {base_rule}",
            render_yaml_list("mode_rules", mode_rules),
            render_yaml_list("core_standards", core_standards),
            render_yaml_list("conditional_standards", conditional_standards),
            render_yaml_list("capability_skills", capability_skills),
            "---",
            "",
            "# worker-task：測試批次",
            "",
            "## 目標",
            "",
            goal,
            "",
            "## 開工前必讀",
            "",
            f"- 任務依據：{context}",
            f"- 專案規範：{guide}",
            "",
            "## 要做的任務",
            "",
            tasks,
            "",
            "## 要刪除的舊碼",
            "",
            deletions,
            "",
            delete_sentence,
            "",
            "## 範圍",
            "",
            scope,
            "",
            "## 啟動、驗證與環境注意",
            "",
            run_env,
            "",
            "## 驗收方式",
            "",
            acceptance,
            "",
            commit_sentence,
            "",
        ]
    )


def make_reviewer(
    mode: str | None = "implement",
    axis: str = "full",
    base_rule: str = BASE,
    mode_rules: list[str] | None = None,
    core_standards: list[str] | None = None,
    conditional_standards: list[str] | None = None,
    capability_skills: list[str] | None = None,
    context: str = "`openspec/changes/x/spec.md`",
    diff: str = "`git diff HEAD~1..HEAD`",
    guide: str = "`AGENTS.md`",
    run_env: str = "無",
) -> str:
    if mode_rules is None:
        mode_rules = []
    if core_standards is None:
        core_standards = [DONE] if axis == "spec" else [STRUCT, TEST, DONE]
    if conditional_standards is None:
        conditional_standards = []
    if capability_skills is None:
        capability_skills = []
    fm_lines = ["---", "role: reviewer"]
    if mode is not None:
        fm_lines.append(f"mode: {mode}")
    fm_lines.extend(
        [
            f"axis: {axis}",
            f"base_rule: {base_rule}",
            render_yaml_list("mode_rules", mode_rules),
            render_yaml_list("core_standards", core_standards),
            render_yaml_list("conditional_standards", conditional_standards),
            render_yaml_list("capability_skills", capability_skills),
            "---",
        ]
    )
    return "\n".join(
        fm_lines
        + [
            "",
            "# reviewer-task：獨立審查",
            "",
            "## 審查材料",
            "",
            f"- 任務依據：{context}",
            f"- 比對基準：{diff}",
            f"- 專案規範：{guide}",
            f"- 啟動、驗證與環境注意：{run_env}",
            "",
        ]
    )


class CheckTaskBriefTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_check(self, text: str | bytes, args: list[str]) -> tuple[int, dict | str]:
        brief = self.root / "brief.md"
        if isinstance(text, bytes):
            brief.write_bytes(text)
        else:
            brief.write_text(text, encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, "-B", str(CHECK_SCRIPT), *args, "--json", str(brief)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.stdout.strip():
            return proc.returncode, json.loads(proc.stdout)
        return proc.returncode, proc.stderr.strip()

    def assert_ok(self, text: str | bytes, args: list[str]) -> None:
        rc, data = self.run_check(text, args)
        self.assertEqual(rc, 0, f"expected PASS for {args}, got rc={rc}: {data}")

    def assert_fails_with(self, text: str | bytes, args: list[str], needle: str) -> None:
        rc, data = self.run_check(text, args)
        self.assertEqual(rc, 1, f"expected FAIL ({needle}) for {args}, got rc={rc}: {data}")
        assert isinstance(data, dict)
        joined = " | ".join(data["errors"])
        self.assertIn(needle, joined, f"expected '{needle}' in errors: {data['errors']}")

    def test_all_template_examples_pass_and_skeletons_fail(self) -> None:
        for ex_path, args in [
            (WORKER_EX, ["--role", "worker", "--mode", "implement"]),
            (REVIEWER_EX, ["--role", "reviewer", "--mode", "implement"]),
            (SCANNER_EX, ["--role", "scanner"]),
            (RESEARCHER_EX, ["--role", "researcher"]),
        ]:
            self.assert_ok(rewrite_root(ex_path.read_text(encoding="utf-8")), args)

        for skel_path, args in [
            (WORKER_SKEL, ["--role", "worker", "--mode", "implement"]),
            (REVIEWER_SKEL, ["--role", "reviewer", "--mode", "implement"]),
            (SCANNER_SKEL, ["--role", "scanner"]),
            (RESEARCHER_SKEL, ["--role", "researcher"]),
        ]:
            self.assert_fails_with(skel_path.read_text(encoding="utf-8"), args, "填位符號")

    def test_required_rules_matrix_and_isolation_exhaustively(self) -> None:
        worker_cases = [
            ("implement", False, [], [STRUCT, TEST, DONE]),
            ("fix", False, [REPRO], [STRUCT, TEST, DONE]),
            ("fix", True, [REPRO, PERF], [STRUCT, TEST, DONE]),
            ("refactor", False, [REFAC], [STRUCT, TEST, DONE]),
            ("mixed", False, [REPRO, REFAC], [STRUCT, TEST, DONE]),
            ("mixed", True, [REPRO, REFAC, PERF], [STRUCT, TEST, DONE]),
        ]
        for mode, perf, m_rules, c_rules in worker_cases:
            tasks = "- [fix] 修 A\n- [refactor] 搬 B" if mode == "mixed" else "- 1.1 實作"
            args = ["--role", "worker", "--mode", mode] + (["--perf"] if perf else [])
            self.assert_ok(
                make_worker(mode=mode, mode_rules=m_rules, core_standards=c_rules, tasks=tasks),
                args,
            )
            for drop in c_rules:
                remaining = [r for r in c_rules if r != drop]
                self.assert_fails_with(
                    make_worker(mode=mode, mode_rules=m_rules, core_standards=remaining, tasks=tasks),
                    args,
                    f"core_standards` 缺少必附規則（panda-standards/rules/{Path(drop).name}）",
                )
            for drop in m_rules:
                remaining = [r for r in m_rules if r != drop]
                self.assert_fails_with(
                    make_worker(mode=mode, mode_rules=remaining, core_standards=c_rules, tasks=tasks),
                    args,
                    "mode_rules` 缺少必附規則",
                )

        # 模式規則混放檢查
        self.assert_fails_with(make_worker(mode_rules=[REPRO]), ["--role", "worker", "--mode", "implement"], "implement 模式的 `mode_rules` 必須為 `[]`")
        self.assert_fails_with(make_worker(mode="refactor", mode_rules=[REFAC, REPRO]), ["--role", "worker", "--mode", "refactor"], "refactor 模式的 `mode_rules` 不可夾帶")
        self.assert_fails_with(make_worker(mode="refactor", mode_rules=[REFAC, PERF]), ["--role", "worker", "--mode", "refactor"], "refactor 模式的 `mode_rules` 不可夾帶")
        self.assert_fails_with(make_worker(mode="fix", mode_rules=[REPRO, REFAC]), ["--role", "worker", "--mode", "fix"], "fix 模式的 `mode_rules` 不可夾帶")

        reviewer_cases = [
            ("implement", "full", False, [], [STRUCT, TEST, DONE]),
            ("fix", "full", False, [REPRO], [STRUCT, TEST, DONE]),
            ("fix", "full", True, [REPRO, PERF], [STRUCT, TEST, DONE]),
            ("refactor", "full", False, [REFAC], [STRUCT, TEST, DONE]),
            ("mixed", "full", False, [REPRO, REFAC], [STRUCT, TEST, DONE]),
            ("implement", "standards", False, [], [STRUCT, TEST, DONE]),
            ("refactor", "standards", False, [REFAC], [STRUCT, TEST, DONE]),
            (None, "spec", False, [], [DONE]),
        ]
        for mode, axis, perf, m_rules, c_rules in reviewer_cases:
            args = ["--role", "reviewer", "--axis", axis]
            if mode:
                args += ["--mode", mode]
            if perf:
                args.append("--perf")
            self.assert_ok(
                make_reviewer(mode=mode, axis=axis, mode_rules=m_rules, core_standards=c_rules),
                args,
            )
            for drop in c_rules:
                remaining = [r for r in c_rules if r != drop]
                self.assert_fails_with(
                    make_reviewer(mode=mode, axis=axis, mode_rules=m_rules, core_standards=remaining),
                    args,
                    f"core_standards` 缺少必附規則（panda-standards/rules/{Path(drop).name}）",
                )
            for drop in m_rules:
                remaining = [r for r in m_rules if r != drop]
                self.assert_fails_with(
                    make_reviewer(mode=mode, axis=axis, mode_rules=remaining, core_standards=c_rules),
                    args,
                    "mode_rules` 缺少必附規則",
                )

        # 規格軸隔離檢查：core_standards 必須剛好只有完成標準.md，且 mode_rules／conditional_standards 為空，capability_skills 不可塞標準規則
        for extra in (STRUCT, TEST, SEC, REPRO):
            self.assert_fails_with(
                make_reviewer(mode=None, axis="spec", core_standards=[DONE, extra]),
                ["--role", "reviewer", "--axis", "spec"],
                f"只可放完成標準.md，不可夾帶：{Path(extra).name}",
            )
        self.assert_fails_with(
            make_reviewer(mode=None, axis="spec", mode_rules=[REPRO], core_standards=[DONE]),
            ["--role", "reviewer", "--axis", "spec"],
            "mode_rules` 必須為 `[]`",
        )
        self.assert_fails_with(
            make_reviewer(mode=None, axis="spec", conditional_standards=[SEC], core_standards=[DONE]),
            ["--role", "reviewer", "--axis", "spec"],
            "conditional_standards` 必須為 `[]`",
        )
        self.assert_fails_with(
            make_reviewer(mode=None, axis="spec", capability_skills=[STRUCT], core_standards=[DONE]),
            ["--role", "reviewer", "--axis", "spec"],
            "不可夾帶標準規則檔：結構標準.md",
        )

        # scanner、researcher、verifier
        scanner_ok = f"---\nrole: scanner\nbase_rule: {BASE}\ncore_standards:\n  - {AUDIT_CRIT}\n  - {STRUCT}\n---\n# scanner\n"
        self.assert_ok(scanner_ok, ["--role", "scanner"])
        self.assert_fails_with(scanner_ok.replace(f"  - {AUDIT_CRIT}\n", ""), ["--role", "scanner"], "掃描與候選判準.md")
        self.assert_fails_with(scanner_ok.replace(f"  - {STRUCT}\n", ""), ["--role", "scanner"], "結構標準.md")

        researcher_ok = f"---\nrole: researcher\nbase_rule: {BASE}\ncore_standards:\n  - {RESEARCH_CRIT}\n---\n# researcher\n"
        self.assert_ok(researcher_ok, ["--role", "researcher"])
        self.assert_fails_with(
            researcher_ok.replace(f"  - {RESEARCH_CRIT}", f"  - {DONE}"),
            ["--role", "researcher"],
            "拆題與來源查證判準.md",
        )

        verifier_ok = f"---\nrole: verifier\nbase_rule: {BASE}\n---\n# verifier\n"
        self.assert_ok(verifier_ok, ["--role", "verifier"])
        self.assert_fails_with(
            verifier_ok.replace(BASE, STRUCT),
            ["--role", "verifier"],
            "base_rule` 必須指向子代理通用準則",
        )

    def test_yaml_frontmatter_syntax_types_and_cli_consistency(self) -> None:
        w = make_worker()
        # 合法 YAML：行尾註解、跨行 flow list、尾逗號、BOM、CRLF、單雙引號
        for valid in [
            w.replace("conditional_standards: []", "conditional_standards: [] # 沒碰到"),
            w.replace("core_standards:\n", "core_standards: # 角色必附\n"),
            w.replace(f"  - {DONE}", f"  - {DONE} # 完成"),
            f"---\nrole: scanner\nbase_rule: \"{BASE}\" # 註解\ncore_standards: ['{AUDIT_CRIT}', \"{STRUCT}\",] # 必附\n---\n# ok\n",
            f"---\nrole: scanner\nbase_rule: {BASE}\ncore_standards: [\n  {AUDIT_CRIT},\n  {STRUCT}\n]\n---\n# ok\n",
            w.replace("\n", "\r\n").encode("utf-8"),
            b"\xef\xbb\xbf" + w.replace("\n", "\r\n").encode("utf-8"),
        ]:
            args = ["--role", "scanner"] if isinstance(valid, str) and "role: scanner" in valid else ["--role", "worker", "--mode", "implement"]
            self.assert_ok(valid, args)

        # 不合法 YAML：缺頭、缺尾、Tab、縮排不一致、冒號無空白、語法錯、無所屬項目、重複／未知／缺 key、引號未閉合、行內陣列未閉合／空項、純量與陣列型別錯誤
        for bad, args, needle in [
            ("# no frontmatter\n", ["--role", "verifier"], "開頭缺少 YAML frontmatter"),
            (f"---\nrole: verifier\nbase_rule: {BASE}\n", ["--role", "verifier"], "結尾 `---`"),
            (f"---\nrole: scanner\nbase_rule: {BASE}\ncore_standards:\n\t- {AUDIT_CRIT}\n---\n", ["--role", "scanner"], "Tab"),
            (w.replace(f"  - {TEST}", f" - {TEST}"), ["--role", "worker", "--mode", "implement"], "縮排不一致"),
            (w.replace("role: worker", "role:worker"), ["--role", "worker", "--mode", "implement"], "語法不合法"),
            (f"---\nrole: verifier\nbase_rule: {BASE}\nnot a valid yaml line\n---\n", ["--role", "verifier"], "語法不合法"),
            (f"---\n- {BASE}\nrole: verifier\nbase_rule: {BASE}\n---\n", ["--role", "verifier"], "無所屬欄位"),
            (f"---\nrole: verifier\nrole: verifier\nbase_rule: {BASE}\n---\n", ["--role", "verifier"], "重複定義欄位"),
            (f"---\nrole: verifier\nbase_rule: {BASE}\nunknown_key: foo\n---\n", ["--role", "verifier"], "不屬於 verifier 角色的欄位"),
            (w.replace("capability_skills: []\n", ""), ["--role", "worker", "--mode", "implement"], "缺少必填欄位：`capability_skills`"),
            (f'---\nrole: verifier\nbase_rule: "{BASE}\n---\n', ["--role", "verifier"], "引號未閉合"),
            (w.replace("role: worker", 'role: "worker" extra'), ["--role", "worker", "--mode", "implement"], "引號結尾有多餘字元"),
            (w.replace("mode_rules: []", "mode_rules: ["), ["--role", "worker", "--mode", "implement"], "缺少結尾 `]`"),
            (w.replace("mode_rules: []", f'mode_rules: ["{REPRO}]'), ["--role", "worker", "--mode", "implement"], "行內陣列引號未閉合"),
            (w.replace("mode_rules: []", f"mode_rules: [{REPRO}, , {REFAC}]"), ["--role", "worker", "--mode", "implement"], "空白項目"),
            (w.replace("mode_rules: []", 'mode_rules: [""]'), ["--role", "worker", "--mode", "implement"], "空白字串"),
            (w.replace("mode_rules: []", "mode_rules:\n  -"), ["--role", "worker", "--mode", "implement"], "陣列項目不可空白"),
            (w.replace("role: worker", "role: [worker]"), ["--role", "worker", "--mode", "implement"], "純量欄位 `role` 必須填寫非空字串"),
            (w.replace("mode_rules: []", "mode_rules: 無"), ["--role", "worker", "--mode", "implement"], "必須使用 YAML 清單格式"),
            (w.replace("mode_rules: []", "mode_rules:"), ["--role", "worker", "--mode", "implement"], "必須使用 YAML 清單格式"),
        ]:
            self.assert_fails_with(bad, args, needle)

        # CLI 與 frontmatter 的 role / mode / axis 一致性與非法值
        self.assert_fails_with(make_worker(mode="fix", mode_rules=[REPRO]), ["--role", "worker", "--mode", "implement"], "與 --mode implement 不符")
        self.assert_fails_with(make_reviewer(axis="full"), ["--role", "reviewer", "--mode", "implement", "--axis", "standards"], "與 --axis standards 不符")
        self.assert_fails_with(make_reviewer(axis="full"), ["--role", "reviewer", "--axis", "spec"], "與 --axis spec 不符")
        self.assert_fails_with(make_reviewer(axis="weird"), ["--role", "reviewer", "--mode", "implement"], "axis` 為不合法值")
        self.assert_fails_with(make_worker(), ["--role", "reviewer", "--mode", "implement"], "與 --role reviewer 不符")
        self.assert_fails_with(make_worker(mode="badmode"), ["--role", "worker", "--mode", "implement"], "mode` 為不合法值")

    def test_paths_symlink_and_all_forbidden_workflow_skills(self) -> None:
        for bad_path, needle in [
            ("../panda-standards/rules/安全標準.md", "完整絕對路徑"),
            ("安全標準.md", "完整絕對路徑"),
            (".agents/skills/panda-fix/SKILL.md", "完整絕對路徑"),
            ("~/.agents/skills/panda-standards/rules/安全標準.md", "完整絕對路徑"),
            (f"{S}/panda-standards/rules/不存在.md", "檔案不存在"),
            (f"{S}/panda-standards/rules", "不可指向目錄"),
        ]:
            self.assert_fails_with(
                make_worker(conditional_standards=[bad_path]),
                ["--role", "worker", "--mode", "implement"],
                needle,
            )
        self.assert_fails_with(
            make_worker(base_rule=f"{S}/panda-standards/rules/不存在.md"),
            ["--role", "worker", "--mode", "implement"],
            "frontmatter `base_rule` 指定的檔案不存在",
        )

        # 逐一驗證全部 20 個流程類 skill（含 SKILL.md、大小寫變化與目錄，不跳過不存在項目）
        for skill_name in EXPECTED_FORBIDDEN_WORKFLOW_SKILLS:
            self.assert_fails_with(
                make_worker(capability_skills=[f"{S}/{skill_name}/SKILL.md"]),
                ["--role", "worker", "--mode", "implement"],
                "流程類 skill",
            )
            self.assert_fails_with(
                make_worker(capability_skills=[f"{S}/{skill_name}/"]),
                ["--role", "worker", "--mode", "implement"],
                "流程類 skill 目錄",
            )
        self.assert_fails_with(
            make_worker(capability_skills=[f"{S}/panda-fix/skill.md"]),
            ["--role", "worker", "--mode", "implement"],
            "流程類 skill",
        )
        self.assert_fails_with(
            make_worker(capability_skills=[f"{S}/Panda-Fix/SKILL.md"]),
            ["--role", "worker", "--mode", "implement"],
            "流程類 skill",
        )
        self.assert_ok(
            make_worker(capability_skills=[BROWSER_SKILL]),
            ["--role", "worker", "--mode", "implement"],
        )

        # Symlink 路徑完全相容
        link_root = self.root / "skills-link"
        link_root.symlink_to(SKILLS_ROOT)
        sym_brief = make_worker(
            base_rule=f"{link_root}/panda-standards/rules/子代理通用準則.md",
            core_standards=[
                f"{link_root}/panda-standards/rules/結構標準.md",
                f"{link_root}/panda-standards/rules/測試標準.md",
                f"{link_root}/panda-standards/rules/完成標準.md",
            ],
        )
        self.assert_ok(sym_brief, ["--role", "worker", "--mode", "implement"])

    def test_body_fences_scope_mixed_and_cli_errors(self) -> None:
        # 過去 5 輪打爆 NLP regex 的全部合法正文寫法＋各種合法 Markdown code fence 皆 0 誤報通過
        for ok_brief, args in [
            (
                make_worker(
                    mode="fix",
                    mode_rules=[REPRO],
                    context=(
                        "原重現步驟：開啟 `/users/42`、`/api/orders/submit`、`/home/settings`、`/dev/components`；"
                        "執行 `pnpm test 2>&1 | tee /tmp/not-yet.log` 與 `curl -o /tmp/a.json http://localhost:4310/x`；"
                        "這次不是效能問題；背景取自 `/panda-audit`。"
                    ),
                    guide="`AGENTS.md`、`openspec validate add-handwriting --strict`、`openspec/`",
                    tasks=f"- 1.1 更新 `{S}/panda-fix/SKILL.md` Phase 3\n- 1.2 移除 `<!--` 開頭的殘留",
                    acceptance="- 頁面不再出現 `-->`",
                ),
                ["--role", "worker", "--mode", "fix"],
            ),
            (make_worker(acceptance="- ```bash\n  pnpm test\n  ```"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(tasks="1. ```bash\n   pnpm test\n   ```\n2. 其他"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(tasks="- 1. ```bash\n     pnpm test\n     ```\n- 2. 其他"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(context="`a.md`\n\n> ```\n> ## 目標\n> ```"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(tasks="> ```bash\n> pnpm test\n\n<!-- {{X}} -->\n- 其他"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(tasks="```pnpm test``` 要通過"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(tasks="- 1.1 A\n\n~~~md\n## 目標\n```\n~~~\n- 1.2 B"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(tasks="- 1.1 處理 Markdown\n\n````md\n```\n## 目標\n\n無\n```\n````"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(tasks="- 1.1 A\n\n```html\n<!-- 未閉合\n```\n- 1.2 B", acceptance="- 沒有 `-->`"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(scope="- 不能動：無\n- 可以改（含呼叫端）：\n  ```\n- 不能動：\n  ```"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(scope="- 可以改：\n  - 前端：`src/a.ts`\n  - 後端：`src/b.ts`\n- 不能動：無"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(scope="- 可以改：\n\t- `src/a.ts`\n- 不能動：無"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(scope="- 可以改：`src/a.ts`\n\n補充說明：\n\n  - 不能動：無"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(scope="- 可以改：`src/a.ts`\n - 不能動：無"), ["--role", "worker", "--mode", "implement"]),
            (make_worker(scope="  - 可以改：`src/a.ts`\n  - 不能動：`src/b.ts`\n  - 需要改變時回報。"), ["--role", "worker", "--mode", "implement"]),
            (make_reviewer().replace("- 任務依據：", "  - 任務依據：").replace("- 比對基準：", "  - 比對基準：").replace("- 專案規範：", "  - 專案規範：").replace("- 啟動、驗證與環境注意：", "  - 啟動、驗證與環境注意："), ["--role", "reviewer", "--mode", "implement"]),
            (make_worker().replace("## 目標", "## 目標（本批）") + "\n<!-- 範例：\n```yaml\nmode: {{TASK_MODE}}\n```\n-->\n", ["--role", "worker", "--mode", "implement"]),
            (make_worker(tasks="- 移除 ``<!-- `x` `` 殘留", acceptance="- 不再出現 `-->`"), ["--role", "worker", "--mode", "implement"]),
            (make_worker() + "\n<!-- 未閉合註解結尾\n", ["--role", "worker", "--mode", "implement"]),
        ]:
            self.assert_ok(ok_brief, args)

        # 必填章節、欄位、範圍、要刪除的舊碼與固定邊界句檢查
        for bad, needle in [
            (make_worker(goal="無。"), "## 目標"),
            (make_worker(goal="無（目前沒有）"), "## 目標"),
            (make_worker(goal="- 無\n- 無"), "## 目標"),
            (make_worker(context="（無）"), "任務依據"),
            (make_worker(guide=""), "專案規範"),
            (make_worker().replace("- 專案規範：`AGENTS.md`", "- **專案規範：**"), "專案規範"),
            (make_worker(run_env=""), "啟動、驗證與環境注意"),
            (make_worker(scope="- 可以改：\n- 不能動：`src/b.ts`\n- 需要改變時回報。"), "缺少有效「可以改」"),
            (make_worker(scope="- 可以改：無\n- 不能動：`src/b.ts`\n- 需要改變時回報。"), "缺少有效「可以改」"),
            (make_worker(scope="- 可以改：`src/a.ts`\n- 不能動：\n- 需要改變時回報。"), "缺少「不能動」"),
            (make_worker(scope="- **可以改：** `src/a.ts`\n- **不能動：**"), "缺少「不能動」"),
            (make_worker(scope="- 可以改：`src/a.ts`\n- *不能動：*"), "缺少「不能動」"),
            (make_worker(scope="  - 可以改：`src/a.ts`\n  - 不能動：\n  - 需要改變時回報。"), "缺少「不能動」"),
            (make_worker(scope="- 可以改：`src/a.ts`\n - 不能動：\n - 需要改變時回報。"), "缺少「不能動」"),
            (make_worker() + "\n<!-- {{UNCLOSED_PLACEHOLDER}}\n", "填位符號"),
            (make_worker(deletions=""), "要刪除的舊碼」不可留白"),
            (make_worker(deletions="-"), "要刪除的舊碼」不可留白"),
            (make_worker(deletions="", delete_sentence="- 移除所有引用，但不要自己刪除整個檔案，把可以刪的檔案列在回報，由 orchestrator 刪除。"), "要刪除的舊碼」不可留白"),
            (make_worker(tasks="```\n{{TASK_LIST}}\n```"), "填位符號"),
            (make_worker().replace("## 開工前必讀", "## 其他"), "## 開工前必讀"),
            (make_worker().replace("## 要做的任務", "## 其他"), "## 要做的任務"),
            (make_worker().replace("## 範圍", "## 其他"), "## 範圍"),
            (make_worker().replace("## 驗收方式", "## 其他"), "## 驗收方式"),
            (make_worker(commit_sentence="測試沒過之前不要 commit，通過後每個任務各 commit 一次。"), "不要 commit，也不要改動分支或規格進度，由 orchestrator 處理。"),
            (make_worker(commit_sentence="~~~\n不要 commit，也不要改動分支或規格進度，由 orchestrator 處理。\n~~~"), "不要 commit，也不要改動分支或規格進度，由 orchestrator 處理。"),
            (make_worker(commit_sentence="<!-- 不要 commit，也不要改動分支或規格進度，由 orchestrator 處理。 -->"), "不要 commit，也不要改動分支或規格進度，由 orchestrator 處理。"),
            (make_worker(commit_sentence="<!--\n```\nx\n```\n不要 commit，也不要改動分支或規格進度，由 orchestrator 處理。\n-->"), "不要 commit，也不要改動分支或規格進度，由 orchestrator 處理。"),
            (make_worker(delete_sentence="不要刪除測試檔案，其他舊檔案可以直接刪除。"), "不要自己刪除整個檔案，把可以刪的檔案列在回報，由 orchestrator 刪除。"),
        ]:
            self.assert_fails_with(bad, ["--role", "worker", "--mode", "implement"], needle)

        # mixed 模式嚴格前綴契約（支援 checkbox、反引號、編號、2–3 格縮排與清單外 code fence；擋混寫、縮排／續行混寫、漏標、單一類、空白內容）
        for ok_tasks in [
            "- 1.1 [fix] 修登入，不要順手 refactor\n- 1.2 **[refactor]** 搬匯出，等 1.1 的 fix 完成後再做",
            "- [ ] [fix] 修登入\n  - 補回歸測試\n- [ ] 1.2 `[refactor]` 搬匯出",
            "1. [fix] 修 A\n2. **1.2** [refactor] 搬 B",
            "  - [fix] 縮排兩格修 A\n    - 補測試\n  - [refactor] 縮排兩格搬 B",
            "   - [fix] 縮排三格修 A\n   - [refactor] 縮排三格搬 B",
            "- [fix] 修 A\n\n其他工作：\n\n  - [refactor] 隔段縮排搬 B",
            "- [fix] 修 A\n- [refactor] 搬 B\n> 注意：先做完 [fix] 再做 [refactor]",
            "- [fix] 修 A\n\n- - -\n\n- [refactor] 搬 B\n\n* * *\n\n- [fix] 修 C",
            "- [fix] 修 A\n- [refactor] 搬 B\n\n注意：先做完 [fix] 再做 [refactor]",
            "- [fix] 修 A\n- [refactor] 搬 B\n\n```\n- 未標記範例\n```",
        ]:
            self.assert_ok(make_worker(mode="mixed", mode_rules=[REPRO, REFAC], tasks=ok_tasks), ["--role", "worker", "--mode", "mixed"])

        for bad_tasks, needle in [
            ("- [fix][refactor] 同一步混做", "不可同時混寫"),
            ("- [fix] 修登入，並 [refactor] 抽出 session\n- [refactor] 搬匯出", "不可同時混寫"),
            ("- [fix] 修登入\n  - [refactor] 順便抽 session\n- [refactor] 搬匯出", "不可同時混寫"),
            ("- [fix] 修登入\n\n  [refactor] 順便抽 session\n- [refactor] 搬匯出", "不可同時混寫"),
            ("- [fix] 修登入\n[refactor] 順便抽 session\n- [refactor] 搬匯出", "不可同時混寫"),
            ("- [fix] 修 A\n- [refactor] 搬 B\n+ 漏標項目", "開頭都必須標明"),
            ("- [fix] 修 A\n- [refactor] 搬 B\n 1. 縮排一格漏標", "開頭都必須標明"),
            ("  - [fix] 修登入\n  - 漏標項目\n- [refactor] 搬匯出", "開頭都必須標明"),
            ("- [fix] 修 A\n- [refactor] 搬 B\n\n### 其他\n\n  - 漏標項目", "開頭都必須標明"),
            ("- [fix] 修 A\n- [refactor] 搬 B\n\n其他工作：\n\n  - 漏標項目", "開頭都必須標明"),
            ("- [fix] 修 A\n- [refactor] 搬 B\n---\n  - 漏標項目", "開頭都必須標明"),
            ("- [fix]\n- [refactor]", "沒有任務內容"),
            ("- [fix] 只修 A\n- [fix] 只修 B", "同時包含至少一項"),
            ("全部放散文不列清單", "必須以清單條列任務"),
        ]:
            self.assert_fails_with(make_worker(mode="mixed", mode_rules=[REPRO, REFAC], tasks=bad_tasks), ["--role", "worker", "--mode", "mixed"], needle)

        # reviewer 正文章節與欄位
        for bad, needle in [
            (make_reviewer().replace("## 審查材料", "## 材料"), "缺少必要章節：「## 審查材料」"),
            (make_reviewer(context="無。"), "任務依據"),
            (make_reviewer(diff="暫無"), "比對基準"),
            (make_reviewer(guide=""), "專案規範"),
            (make_reviewer().replace("- 專案規範：`AGENTS.md`", "- **專案規範：**"), "專案規範"),
            (make_reviewer(run_env=""), "啟動、驗證與環境注意"),
        ]:
            self.assert_fails_with(bad, ["--role", "reviewer", "--mode", "implement"], needle)

        # CLI 錯誤、檔案不存在、目錄與非 UTF-8 均回傳 exit 2
        for data, args in [
            ("開工前".encode("big5"), ["--role", "verifier"]),
            (make_worker(), ["--role", "worker"]),
            (make_reviewer(), ["--role", "reviewer"]),
            (make_worker(), ["--role", "worker", "--mode", "implement", "--perf"]),
            (make_reviewer(mode=None, axis="spec"), ["--role", "reviewer", "--axis", "spec", "--mode", "fix", "--perf"]),
            (make_worker(), ["--role", "worker", "--mode", "implement", "--axis", "spec"]),
        ]:
            rc, _ = self.run_check(data, args)
            self.assertEqual(rc, 2, f"expected exit 2 for {args}, got {rc}")

        missing_proc = subprocess.run(
            [sys.executable, "-B", str(CHECK_SCRIPT), "--role", "verifier", str(self.root / "missing.md")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(missing_proc.returncode, 2)
        self.assertIn("找不到任務單檔案", missing_proc.stderr)
        dir_proc = subprocess.run(
            [sys.executable, "-B", str(CHECK_SCRIPT), "--role", "verifier", str(self.root)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(dir_proc.returncode, 2)
        self.assertIn("不是一般檔案", dir_proc.stderr)


if __name__ == "__main__":
    unittest.main()
