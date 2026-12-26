---
name: panda-fix
description: 嚴謹地查出並修好 bug：先做出會重現問題的指令，找到根因才動手，再用同一個指令證明修好。使用者回報壞掉、跳錯、報錯、結果不對、變慢，或說「排查」「debug」「修這個 bug」，或指定 /panda-fix 時使用。
---

# Panda Fix

沒有重現就不猜原因，沒有根因就不改 code。標準在 `../panda-standards/`，路徑以本檔所在目錄為準。標準檔與樣板用讀檔工具開啟，腳本用絕對路徑單獨執行。

# SOP

## Phase 1 -- 做出會重現問題的指令

1. READ 整理使用者看到的現象、預期結果、發生條件與最近的改動；讀專案規範與專案裡 `verify-` 開頭的驗證手冊；再讀取 `../panda-standards/rules/開工標準.md`，依它檢查工作區與分支並記下起點 commit。屬於微改動時照該規則直接改完並回報，不走後面的步驟。
2. READ 讀取 `rules/重現與查因.md`；問題是變慢、操作不順或吃資源時，再讀取 `rules/效能問題.md`。
3. DELEGATE 做出一個會因為這個 bug 而失敗的指令並實際跑過，再縮到最小案例。做不出來就停止，列出試過的方法與需要使用者提供的東西，不往下猜。

## Phase 2 -- 找到根因

1. WRITE 列出可推翻的假設並排序，告知使用者後開始驗證。
2. DELEGATE 逐一驗證，一次只改一個變因，直到有執行期證據支持其中一個。
3. THINK 使用者只要求排查時，在這裡停止並回報根因、證據與建議修法。

## Phase 3 -- 修正

1. READ 讀取 `../panda-standards/rules/結構標準.md` 與 `../panda-standards/rules/測試標準.md`，決定修在哪一層；再對照 `../panda-standards/SKILL.md` Phase 1，讀取這次碰得到的其他標準（API、安全、資料遷移、查證官方文件）；碰到自主界線就先問。
2. DELEGATE 動手前先搜尋同樣的錯誤是否出現在別處；範圍內的納入本次一起修，範圍外的列入回報。
3. WRITE 單一或小範圍修正由 orchestrator 直接做：先把最小案例寫成會失敗的測試並確認失敗原因正確，再做證據支持的最小修正。找不到適合的測試位置時，記錄原因並改用重現指令驗證。
4. DELEGATE 多項獨立修補或跨模組大型修復批次需要派 worker 時，讀取 `../panda-standards/rules/派工與審查規則.md`，確認 worker 模型已由使用者明確選定（未指定時先執行 `uv run <本 skill 目錄>/../panda-standards/scripts/list_paseo_profiles.py` 跳出選單並停等，不可直接以建議選項開始），再依 `../panda-standards/templates/worker-task.md` 與 `../panda-standards/templates/worker-task.example.md` 寫出模式為 `fix` 的任務單（帶入原重現指令與已載入的排查規則），執行 `uv run <本 skill 目錄>/../panda-standards/scripts/check_task_brief.py --role worker --mode fix [--perf] <任務單路徑>` 通過後一次交給一個 worker；每批回報後由 orchestrator 讀 diff、實跑驗證、處理待刪檔案並提交。

## Phase 4 -- 證明修好並交付

1. READ 讀取 `../panda-standards/rules/完成標準.md`，重跑原本的重現指令、新測試與完整測試，移除所有除錯碼與暫時檔。
2. WRITE 若修正跨模組、碰到資料或公開 API，或可能屬於高風險改動，確認已讀取 `../panda-standards/rules/派工與審查規則.md` 並盤點需派出的 reviewer 名額；有任一代理尚未由使用者指定模型時，執行 `uv run <本 skill 目錄>/../panda-standards/scripts/list_paseo_profiles.py`，依已載入規則為每個未指定代理跳出選單並停下等待回覆，收到明確選擇前不派工（不可直接以建議選項開始）。
3. DELEGATE 需要獨立審查時，依使用者為每個代理選定的模型與 `../panda-standards/templates/reviewer-task.md`、`../panda-standards/templates/reviewer-task.example.md` 寫出模式為 `fix` 的任務單（帶入原重現指令與已載入的排查規則），執行 `uv run <本 skill 目錄>/../panda-standards/scripts/check_task_brief.py --role reviewer --mode fix [--perf] <任務單路徑>` 通過後派獨立審查，並依已載入規則查證意見。
4. WRITE 提交尚未提交的修正（若有），訊息寫明根因；依已載入的完成標準回報：壞在哪、為什麼、怎麼修、修正前後的執行結果、同類問題與未驗證項目。push 與開 PR 等使用者開口；要開 PR 時讀取 `../panda-standards/rules/PR說明標準.md`。
