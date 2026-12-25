---
name: dev-standards
description: dev-implement、dev-fix、dev-refactor 共用的結構標準、測試標準、完成標準，以及派工與審查規則。由這三個 skill 按路徑讀取，不單獨啟動。
disable-model-invocation: true
---

# Dev Standards

三個開發 skill 共用的單一溯源。標準只寫在這裡，其他 skill 只引用，不重述。

# SOP

## Phase 1 -- 依當下動作載入對應標準

1. READ 決定模組分工、資料形狀、要刪的舊碼，或判斷某個改動能不能自己決定時，讀取 `rules/結構標準.md`。
2. READ 要寫、改或審測試時，讀取 `rules/測試標準.md`。
3. READ 準備宣告一個批次或整件工作完成時，讀取 `rules/完成標準.md`。

## Phase 2 -- 派工與獨立審查

1. READ 需要派寫手或審查者時，讀取 `rules/派工與審查規則.md`。
2. DELEGATE 需要讓使用者選模型時，執行 `uv run <dev-standards 目錄>/scripts/list_paseo_profiles.py` 取得 Paseo profiles 與實際模型；使用者選定後，加上 `--profile <id>` 重跑，取得派工要用的參數。
3. WRITE 派寫手前，依 `templates/寫手任務單.md` 的骨架並參考 `templates/寫手任務單.example.md` 寫出任務單。
4. WRITE 派審查者前，依 `templates/審查任務單.md` 的骨架並參考 `templates/審查任務單.example.md` 寫出任務單。
