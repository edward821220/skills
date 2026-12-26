---
role: worker
mode: implement
base_rule: /Users/edward/.agents/skills/panda-standards/rules/子代理通用準則.md
mode_rules: []
core_standards:
  - /Users/edward/.agents/skills/panda-standards/rules/結構標準.md
  - /Users/edward/.agents/skills/panda-standards/rules/測試標準.md
  - /Users/edward/.agents/skills/panda-standards/rules/完成標準.md
conditional_standards:
  - /Users/edward/.agents/skills/panda-standards/rules/安全標準.md
capability_skills:
  - /Users/edward/.agents/skills/agent-browser/SKILL.md
---

# worker-task：批次 1，逐題交卷

開工前請先完整閱讀並遵守上方 frontmatter 指定的 `base_rule`、`mode_rules`、`core_standards`、`conditional_standards` 與 `capability_skills`。你是這個批次唯一的 worker，只做這份任務單的內容，完成後把回報寫到 `/tmp/panda-add-handwriting/batch-1-report.md` 並停止。

## 目標

使用者寫完一題按下交卷後，筆跡會存下來，重新整理也不會消失。

## 開工前必讀

- 任務依據：`openspec/changes/add-handwriting/specs/drill/spec.md`、`/tmp/panda-add-handwriting/structure.md`
- 專案規範：`AGENTS.md`

## 要做的任務

- 1.1 建立 `Submission` 型別與儲存介面
- 1.2 交卷按鈕與已交卷狀態

## 已定的結構與前提

- `Submission` 由 `src/drill/submissions.ts` 擁有，元件只透過 `submit()` 和 `list()` 存取
- 狀態用可辨識聯集：`draft`、`submitting`、`submitted`、`failed`

## 要刪除的舊碼

- `src/drill/localAnswers.ts` 與它的測試，由 `submissions.ts` 取代

移除所有引用，但不要自己刪除整個檔案，把可以刪的檔案列在回報，由 orchestrator 刪除。

## 範圍

- 可以改：`src/drill/`、`tests/drill/`
- 不能動：`src/sync/`、資料庫遷移檔
- 需要改變既有約定行為、公開 API、資料結構或範圍外模組時，寫進回報後停止，不要自行決定。

## 啟動、驗證與環境注意

- 啟動方式：`pnpm dev --port 4310`，開啟 `/drill/1`；測試完關閉自己啟動的 dev server。
- 資料隔離：只使用本機測試帳號，不可連上正式資料庫或外部付費批改 API。
- 環境注意：無。

## 驗收方式

- `pnpm test tests/drill` 通過，包含「重複交卷只算一次」
- 用 `agent-browser` 在 `/drill/1` 寫一題並交卷，重新整理後筆跡仍在
- `rg localAnswers` 只剩待刪除的兩個檔案本身

## 回報格式

1. 做了什麼：逐項對應任務
2. 證據：實際執行的指令與結果（標示做到「讀過程式碼」「跑過腳本」或「操作過 app」；新行為或修錯須附先失敗後通過紀錄）
3. 沒做到、不確定，或途中額外取用的能力 skill
4. 需要決定的事
5. 改動的檔案，以及可以刪除的檔案

不要 commit，也不要改動分支或規格進度，由 orchestrator 處理。不要勾選 `tasks.md`。
