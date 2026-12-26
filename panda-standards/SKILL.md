---
name: panda-standards
description: panda- 開頭的開發 skills 共用的結構、測試、完成、API 設計、安全、資料遷移、查證官方文件、文件與 PR 說明標準，以及派工與審查規則。由這些 skills 與 clarify 按路徑讀取，不單獨啟動。
disable-model-invocation: true
---

# Panda Standards

開發 skills 共用的唯一來源。標準只寫在這裡，其他 skill 只引用，不重述。

# SOP

## Phase 1 -- 依當下動作載入對應標準

1. READ 動手改專案檔案前，讀取 `rules/開工標準.md`，檢查工作區與分支，並判斷是不是微改動。
2. READ 決定模組分工、資料形狀、要刪的舊碼，或判斷某個改動能不能自己決定時，讀取 `rules/結構標準.md`。
3. READ 要寫、改或審測試時，讀取 `rules/測試標準.md`。
4. READ 設計、修改或審查 HTTP API、服務間呼叫、事件或對外函式庫介面時，讀取 `rules/API設計標準.md`。
5. READ 碰到登入與權限、外部輸入、機密、個資、金流、對外請求、模型輸出、刪除或覆寫檔案、新增套件時，讀取 `rules/安全標準.md`。
6. READ 改資料庫結構、已儲存資料的格式，或停用還有人用的功能時，讀取 `rules/資料遷移標準.md`。
7. READ 要用專案沒用過的框架功能或套件 API、升級版本，或依賴平台限制時，讀取 `rules/查證官方文件.md`。
8. READ 撰寫、更新或檢查工程文件時，讀取 `rules/文件標準.md`。
9. READ 準備宣告一個批次或整件工作完成時，讀取 `rules/完成標準.md`。
10. READ 使用者要求開 PR 或寫 PR 說明時，讀取 `rules/PR說明標準.md`。

## Phase 2 -- 派工與獨立審查

1. READ 需要派 worker、reviewer、scanner、researcher 或 verifier 時，讀取 `rules/派工與審查規則.md`，並依已載入規則決定任務單 frontmatter 應填的方法論規則、條件觸發標準、授權能力 skill 與環境注意（`base_rule` 一律指向 `rules/子代理通用準則.md`）。
2. DELEGATE 任何派工前，依已載入規則盤點所有尚未指定模型的代理；只要有任一代理未由使用者指定，執行 `uv run <panda-standards 目錄>/scripts/list_paseo_profiles.py` 取得全部 Paseo profiles，為每個未指定代理跳出選單並停下等待回覆（不可直接以建議選項開始）；收到全部選定後，加上 `--profile <id>` 重跑取得派工參數。
3. WRITE 派 worker 前，依 `templates/worker-task.md` 的骨架並參考 `templates/worker-task.example.md` 寫出任務單。
4. WRITE 派 reviewer 前，依 `templates/reviewer-task.md` 的骨架並參考 `templates/reviewer-task.example.md` 寫出任務單。
5. DELEGATE 執行 `paseo run` 前，執行 `uv run <panda-standards 目錄>/scripts/check_task_brief.py --role <worker|reviewer|scanner|researcher|verifier> [--mode <implement|fix|refactor|mixed>] [--axis <full|spec|standards>] [--perf] <任務單路徑>` 確認任務單齊全；未通過時補齊再派工。
