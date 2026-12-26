# worker-task：{{BATCH_TITLE}}

開工前請先完整閱讀並遵守子代理通用準則：`{{SUBAGENT_BASE_RULES_PATH}}`。你是這個批次唯一的 worker，只做這份任務單的內容，完成後把回報寫到 `{{REPORT_PATH}}` 並停止。

## 目標

{{GOAL}}

## 開工前必讀

- 需求：{{SPEC_PATHS}}
- 結構設計：{{STRUCTURE_DESIGN_PATH}}
- 結構標準：{{STRUCTURE_STANDARD_PATH}}
- 測試標準：{{TEST_STANDARD_PATH}}
- 其他相關標準：{{OTHER_STANDARD_PATHS}}
- 專案規範：{{PROJECT_GUIDE_PATHS}}

## 要做的任務

{{TASK_LIST}}

## 已定的結構

{{STRUCTURE_DECISIONS}}

## 要刪除的舊碼

{{DELETIONS}}

移除所有引用，但不要自己刪除整個檔案；把可以刪的檔案列在回報，由 orchestrator 刪除。

## 範圍

- 可以改：{{ALLOWED_SCOPE}}
- 不能動：{{FORBIDDEN_SCOPE}}
- 需要改變 spec 行為、公開 API、資料結構或範圍外模組時，寫進回報後停止，不要自行決定。

## 驗收方式

{{ACCEPTANCE_CHECKS}}

## 回報格式

1. 做了什麼：逐項對應任務
2. 證據：實際執行的指令與結果，含先失敗後通過的測試
3. 沒做到或不確定的地方
4. 需要決定的事
5. 改動的檔案，以及可以刪除的檔案

不要 commit，不要勾選 `tasks.md`，由 orchestrator 處理。
