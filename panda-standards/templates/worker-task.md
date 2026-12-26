---
role: worker
mode: {{TASK_MODE}}
base_rule: {{SUBAGENT_BASE_RULES_PATH}}
mode_rules:
  - {{MODE_RULE_PATHS}}
core_standards:
  - {{CORE_STANDARD_PATHS}}
conditional_standards:
  - {{CONDITIONAL_STANDARD_PATHS}}
capability_skills:
  - {{CAPABILITY_SKILL_PATHS}}
---

# worker-task：{{BATCH_TITLE}}

開工前請先完整閱讀並遵守上方 frontmatter 指定的 `base_rule`、`mode_rules`、`core_standards`、`conditional_standards` 與 `capability_skills`。你是這個批次唯一的 worker，只做這份任務單的內容，完成後把回報寫到 `{{REPORT_PATH}}` 並停止。

## 目標

{{GOAL}}

## 開工前必讀

- 任務依據：{{TASK_CONTEXT_PATHS}}
- 專案規範：{{PROJECT_GUIDE_PATHS}}

## 要做的任務

{{TASK_LIST}}

## 已定的結構與前提

{{STRUCTURE_DECISIONS}}

## 要刪除的舊碼

{{DELETIONS}}

移除所有引用，但不要自己刪除整個檔案，把可以刪的檔案列在回報，由 orchestrator 刪除。

## 範圍

- 可以改：{{ALLOWED_SCOPE}}
- 不能動：{{FORBIDDEN_SCOPE}}
- 需要改變既有約定行為、公開 API、資料結構或範圍外模組時，寫進回報後停止，不要自行決定。

## 啟動、驗證與環境注意

{{RUN_AND_ENV_NOTES}}

## 驗收方式

{{ACCEPTANCE_CHECKS}}

## 回報格式

1. 做了什麼：逐項對應任務
2. 證據：實際執行的指令與結果（標示做到「讀過程式碼」「跑過腳本」或「操作過 app」；新行為或修錯須附先失敗後通過紀錄）
3. 沒做到、不確定，或途中額外取用的能力 skill
4. 需要決定的事
5. 改動的檔案，以及可以刪除的檔案

不要 commit，也不要改動分支或規格進度，由 orchestrator 處理。

<!-- frontmatter 的 mode 填寫 implement、fix、refactor 或 mixed；沒有項目的陣列欄位一律寫成 []（例如 mode_rules: []）。core_standards 須含結構標準、測試標準與完成標準的絕對路徑；mode_rules 依派工與審查規則 Rule 4 填寫（implement 填 []；fix 填重現與查因.md，效能問題加填效能問題.md；refactor 填行為不變的驗證.md；mixed 兩者皆填，且「要做的任務」每條清單項開頭須標明 [fix] 或 [refactor]，同時包含兩類）。正文的專案規範、要刪除的舊碼、啟動與環境注意若真的沒有，明確填「無」，不要空白略過。屬 OpenSpec 任務時，於結尾補註「不要勾選 tasks.md」。 -->
