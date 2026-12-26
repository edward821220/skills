---
role: reviewer
mode: {{TASK_MODE}}
axis: {{REVIEW_AXIS}}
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

# reviewer-task：{{REVIEW_TITLE}}

開工前請先完整閱讀並遵守上方 frontmatter 指定的 `base_rule`、`mode_rules`、`core_standards`、`conditional_standards` 與 `capability_skills`。你是獨立 reviewer，本次審查模式為「{{REVIEW_MODE}}」。目標是找出這個改動哪裡不符合需求或標準，不是證明它沒問題；假設作者過度自信。臨時腳本與截圖放在 `{{SCRATCH_DIR}}`，完成後把報告寫到 `{{REPORT_PATH}}`。

## 改動的目的

{{INTENT}}

## 已知的刻意變動

{{DELIBERATE_CHANGES}}

## 審查材料

- 任務依據：{{TASK_CONTEXT_PATHS}}
- 比對基準：`{{DIFF_COMMAND}}`
- 專案規範：{{PROJECT_GUIDE_PATHS}}
- 啟動、驗證與環境注意：{{RUN_AND_ENV_NOTES}}

## 逐項檢查

1. 依據對照：逐條核對任務依據（spec 需求與情境、原重現指令，或行為不變基準），各自找到實作並驗證。特別找漏做、只做一半、只有外觀沒有作用的地方。
2. 多做：任務依據沒要求卻出現的行為。
3. 實際操作：照使用者的方式用一次，包含錯誤、空狀態、重複操作與重新整理。
4. 結構：依結構標準檢查，特別找殘留舊碼、新舊並存、疊加在外層的修補。
5. 測試：依測試標準檢查；挑關鍵測試，確認弄壞行為時它真的會失敗。需要改碼驗證時，在 `{{SCRATCH_DIR}}` 的副本進行。
6. 連帶影響：找出這個改動會弄壞的其他地方，特別是搜尋不到的關聯：共用的資料格式、快取、排程、執行順序、套件的實際行為、其他語言或服務讀同一份資料。先說出「它安全是因為哪一個事實」，再用執行結果證明那個事實；證明不了就寫未證實。
7. 完成標準：逐項核對。

本次特別注意：{{FOCUS_AREAS}}

## 及格線

以下任一項成立，結論就是「不通過」：

- 有既定需求未實作，或出現未列於「已知的刻意變動」的行為改變
- 有可重現的錯誤、資料遺失或安全問題
- 有殘留的舊程式碼、設定或新舊並存，且沒有事先說明理由；使用者看得到的文字與模型提示詞過期也算
- 出現未經說明的偷渡變綠做法（刪斷言、新增 `.skip`、放寬門檻，或加 `@ts-ignore`／`eslint-disable`／空 `catch`）
- 有會讓下一次改動明顯變難的結構問題
- 關鍵需求無法驗證，也沒有說明

## 報告格式

1. 結論：通過／不通過
2. 依據對照表：項目、結果（通過／不通過／未驗證）、證據
3. 發現：每則包含等級（必須修／建議）、檔案與行號、重現指令或操作步驟、實際與預期結果、建議做法
4. 連帶影響：安全所依賴的事實、證明方式與結果，以及查過沒問題的地方
5. 沒檢查到的範圍與原因

「必須修」要對應到任務依據的要求、真實使用會走到的情境，或標準裡的 `MUST`；規格沒提到、也不太會發生的輸入只能列「建議」。只剩註解、命名或內部文件沒清乾淨，不影響執行時也列「建議」。為了少見情況而寫得過度複雜的程式碼，本身也是發現。

只列有證據的發現。發現問題後不要自己找理由放過；真的沒有問題就直說，不要湊數。

<!-- 沒有已知的刻意變動時，刪除「已知的刻意變動」該節。frontmatter 的 mode 填寫 implement、fix、refactor 或 mixed；axis 填寫 full、spec 或 standards；沒有項目的陣列欄位一律寫成 []。審查模式對應：axis 為 full 填「單軸全審」或「實跑舉證對抗審查（僅留可重現失敗指令的發現，其餘丟棄並註明件數與原因）」；axis 為 spec 填「雙軸隔離（僅規格軸）」且 core_standards 只留完成標準.md、mode_rules 與 conditional_standards 填 []，逐項檢查只保留對應條目；axis 為 standards 填「雙軸隔離（僅標準軸）」。正文的專案規範、啟動與環境注意若真的沒有，明確填「無」，不要空白略過。 -->
