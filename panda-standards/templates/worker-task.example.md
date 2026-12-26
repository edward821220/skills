# worker-task：批次 1，逐題交卷

開工前請先完整閱讀並遵守子代理通用準則：`/Users/edward/.agents/skills/panda-standards/rules/子代理通用準則.md`。你是這個批次唯一的 worker，只做這份任務單的內容，完成後把回報寫到 `/tmp/panda-add-handwriting/batch-1-report.md` 並停止。

## 目標

使用者寫完一題按下交卷後，筆跡會存下來，重新整理也不會消失。

## 開工前必讀

- 需求：`openspec/changes/add-handwriting/specs/drill/spec.md`
- 結構設計：`/tmp/panda-add-handwriting/structure.md`
- 結構標準：`/Users/edward/.agents/skills/panda-standards/rules/結構標準.md`
- 測試標準：`/Users/edward/.agents/skills/panda-standards/rules/測試標準.md`
- 其他相關標準：`/Users/edward/.agents/skills/panda-standards/rules/安全標準.md`（作答只能由本人讀寫）
- 專案規範：`AGENTS.md`

## 要做的任務

- 1.1 建立 `Submission` 型別與儲存介面
- 1.2 交卷按鈕與已交卷狀態

## 已定的結構

- `Submission` 由 `src/drill/submissions.ts` 擁有，元件只透過 `submit()` 和 `list()` 存取
- 狀態用可辨識聯集：`draft`、`submitting`、`submitted`、`failed`

## 要刪除的舊碼

- `src/drill/localAnswers.ts` 與它的測試，由 `submissions.ts` 取代

移除所有引用，但不要自己刪除整個檔案；把可以刪的檔案列在回報，由 orchestrator 刪除。

## 範圍

- 可以改：`src/drill/`、`tests/drill/`
- 不能動：`src/sync/`、資料庫遷移檔
- 需要改變 spec 行為、公開 API、資料結構或範圍外模組時，寫進回報後停止，不要自行決定。

## 驗收方式

- `pnpm test tests/drill` 通過，包含「重複交卷只算一次」
- 在瀏覽器寫一題並交卷，重新整理後筆跡仍在
- `rg localAnswers` 只剩待刪除的兩個檔案本身

## 回報格式

1. 做了什麼：逐項對應任務
2. 證據：實際執行的指令與結果，含先失敗後通過的測試
3. 沒做到或不確定的地方
4. 需要決定的事
5. 改動的檔案，以及可以刪除的檔案

不要 commit，不要勾選 `tasks.md`，由 orchestrator 處理。
