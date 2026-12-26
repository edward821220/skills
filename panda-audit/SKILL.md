---
name: panda-audit
description: 掃描整個專案，找出最值得重構的結構問題並排序，只列候選、不改 code。使用者說「掃描專案」「找出該重構的地方」「架構健檢」「技術債盤點」，或指定 /panda-audit 時使用。已經知道要改哪裡用 panda-refactor，審 PR 或 diff 用 human-code-review。
---

# Panda Audit

只找問題，不動程式碼。標準在 `../panda-standards/`，路徑以本檔所在目錄為準。標準檔與樣板用讀檔工具開啟，腳本用絕對路徑單獨執行。

# SOP

## Phase 1 -- 盤點範圍並分區

1. READ 讀專案的 `AGENTS.md`、`CLAUDE.md`、架構文件、詞彙表與 ADR，記下已經決定過的事與使用者提到的痛點。
2. DELEGATE 執行 `uv run <本 skill 目錄>/scripts/partition_codebase.py --repo <專案路徑>` 取得分區、行數與近期改動；使用者指定範圍時加上 `--scope <路徑>`。查看排除清單，有不該排除的就用 `--include <路徑>` 加回來重跑。
3. THINK 只有一區就由 orchestrator 自己掃，直接進 Phase 2。
4. WRITE 超過一區時，讀取 `../panda-standards/rules/派工與審查規則.md`，確認要派出的全部掃描分區；有任一分區的 scanner 尚未由使用者指定模型時，執行 `uv run <本 skill 目錄>/../panda-standards/scripts/list_paseo_profiles.py`。用一則訊息告訴使用者總行數、各分區範圍與代理數，並依已載入規則為每個未指定的 scanner 跳出模型選單（同時提供縮小範圍選項）。收到每個代理的明確模型選擇前不派工，不可直接以建議選項開始。

## Phase 2 -- 掃描每一區

1. READ 讀取 `rules/掃描與候選判準.md` 與 `../panda-standards/rules/結構標準.md`。
2. DELEGATE 多區時，依 `templates/scanner-task.md` 與 `templates/scanner-task.example.md` 為每區寫任務單，用同一支腳本加上 `--area <編號>` 把該區檔案清單存到 `/tmp/panda-audit-<專案>/`，再依使用者為各分區選定的模型與已載入的派工規則派出 scanner；只有一區時，orchestrator 依同一份樣板的檢查項目自己掃，並寫出同樣格式的報告。
3. READ 收齊報告，核對每一區的模組都有交代；缺漏的補掃（同一分區重掃沿用原選定模型，若新增先前未排入的新分區代理則先依已載入派工規則跳出選單並停等選定），補不了就列入未掃描範圍。

## Phase 3 -- 合併與查證

1. THINK 比對各區報告的概念清單，找出跨區重複、同名不同義與互相牽制的地方，單一 scanner 看不到這些。
2. READ 每個候選都由 orchestrator 回到程式碼確認位置、呼叫端與後果，依已載入判準刪掉站不住的。
3. THINK 依已載入判準排序。

## Phase 4 -- 交給使用者挑選

1. WRITE 先說最推薦先做哪一個與原因，再列出候選、已排除的重要疑點與沒掃到的範圍；完整報告放在 `/tmp/panda-audit-<專案>/report.md`。
2. READ 等使用者挑選。行為不變的交給 `panda-refactor`；會改變行為、公開 API 或資料結構的，建議先用 `clarify` 或 `openspec-propose` 定案。不自行開始修改。
3. WRITE 封存自己派出的 agent。
