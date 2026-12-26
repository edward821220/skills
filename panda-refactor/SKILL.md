---
name: panda-refactor
description: 在不改變對外行為的前提下改善程式碼結構：先固定現有行為，定出目標結構，小步搬移並證明行為沒變。使用者說「重構」「整理這段」「清掉 legacy」「拆開這個模組」，或指定 /panda-refactor 時使用。還不知道該改哪裡用 panda-audit，要新增功能請先寫 spec，要修錯誤用 panda-fix。
---

# Panda Refactor

結構改變，行為不變。標準在 `../panda-standards/`，路徑以本檔所在目錄為準。標準檔與樣板用讀檔工具開啟，腳本用絕對路徑單獨執行。

# SOP

## Phase 1 -- 固定現有行為

1. READ 確認使用者想解決的痛點與範圍，讀專案規範與專案裡 `verify-` 開頭的驗證手冊；再讀取 `../panda-standards/rules/開工標準.md`，依它檢查工作區與分支並記下起點 commit。屬於微改動時照該規則直接改完並回報，不走後面的步驟；其餘追過目標模組的呼叫端、資料流，並用 git 紀錄了解它為什麼長這樣。
2. READ 讀取 `rules/行為不變的驗證.md` 與 `../panda-standards/rules/測試標準.md`。
3. DELEGATE 確認現有測試能抓到行為改變；不夠就先補上固定現有行為的檢查，在改結構前跑綠並提交。
4. THINK 過程中發現 bug 或缺少的功能時另外記錄，不混進這次重構。

## Phase 2 -- 定目標結構

1. READ 讀取 `../panda-standards/rules/結構標準.md`，再對照 `../panda-standards/SKILL.md` Phase 1，讀取這次碰得到的其他標準（API、安全、資料遷移、查證官方文件）；找出缺少的結構，並說明改完後哪些分支、層或狀態會消失。說不出會消失什麼，就告訴使用者不值得改並停止。
2. WRITE 整個重構只有一兩個步驟時由 orchestrator 自己搬，不派 worker；超過兩個步驟時預計派 worker。預計會派 worker 或獨立審查時，讀取 `../panda-standards/rules/派工與審查規則.md` 確認需派出的代理清單；有任一代理尚未由使用者指定模型時，執行 `uv run <本 skill 目錄>/../panda-standards/scripts/list_paseo_profiles.py`。用一則訊息向使用者說明目標結構、要刪的東西、步驟與影響範圍，並依已載入規則為每個未指定代理跳出模型選單；凡碰到自主界線或有任一代理待選模型，一律停下等待明確回覆（不可直接以建議選項開始），僅在不派任何代理且未碰自主界線的單檔重構時說明後直接進行。

## Phase 3 -- 小步搬移

1. WRITE 先刪掉死碼與只轉手的層，再搬到新結構。每一步都跑行為檢查並維持綠燈，各自提交；變紅就還原這一步。
2. DELEGATE 更換內部 API 時，同一次改完所有呼叫端並刪除舊的；大量機械式修改寫成腳本執行。用搜尋確認程式碼、測試、設定、文件與字串都沒有殘留。
3. DELEGATE Phase 2 判定需要派 worker 時，依已載入的派工規則與 `../panda-standards/templates/worker-task.md`、`../panda-standards/templates/worker-task.example.md` 寫出模式為 `refactor` 的任務單（帶入行為固定基準與已載入的驗證規則），先確認 worker 模型已由使用者明確選定（若 Phase 2 未預排 worker，先確認已讀取 `../panda-standards/rules/派工與審查規則.md` 並執行 `uv run <本 skill 目錄>/../panda-standards/scripts/list_paseo_profiles.py` 為 worker 跳出選單並停下等待回覆，不可直接以建議選項開始），再執行 `uv run <本 skill 目錄>/../panda-standards/scripts/check_task_brief.py --role worker --mode refactor <任務單路徑>` 通過後一次交給一個 worker 處理一個批次的搬移與驗證；每批回報後由 orchestrator 讀 diff、實跑驗證、處理待刪檔案並提交。

## Phase 4 -- 證明行為沒變並交付

1. READ 讀取 `../panda-standards/rules/完成標準.md`，依已載入的驗證規則比對改動前後的行為，並實際操作一次受影響的功能。
2. WRITE 只動單一檔案的小重構可以省略獨立審查，但要在回報中寫明；其餘情況於派審查前確認本次每個 reviewer 皆已由使用者選定模型，若有尚未指定或中途新增的代理（含原以為只動單檔而未讀派工規則者），先確認已讀取 `../panda-standards/rules/派工與審查規則.md` 並執行 `uv run <本 skill 目錄>/../panda-standards/scripts/list_paseo_profiles.py`，依已載入規則為每個未指定代理跳出選單並停下等待回覆，收到明確選擇前不派工（不可直接以建議選項開始）。
3. DELEGATE 收到每個 reviewer 的明確模型選擇後，依 `../panda-standards/templates/reviewer-task.md` 與 `../panda-standards/templates/reviewer-task.example.md` 寫出模式為 `refactor` 的任務單（帶入行為固定基準、已知的刻意變動與已載入的驗證規則），執行 `uv run <本 skill 目錄>/../panda-standards/scripts/check_task_brief.py --role reviewer --mode refactor <任務單路徑>` 通過後派獨立審查，並依已載入規則查證意見。
4. THINK 確認改完真的比較好懂；沒有就還原，並說明原因。
5. WRITE 依已載入的完成標準回報：消失了什麼、行為不變的證據、另外發現的問題與未驗證項目。push 與開 PR 等使用者開口；要開 PR 時讀取 `../panda-standards/rules/PR說明標準.md`。
