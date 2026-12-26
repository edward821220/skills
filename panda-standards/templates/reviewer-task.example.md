---
role: reviewer
mode: implement
axis: full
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

# reviewer-task：手寫作答與批改

開工前請先完整閱讀並遵守上方 frontmatter 指定的 `base_rule`、`mode_rules`、`core_standards`、`conditional_standards` 與 `capability_skills`。你是獨立 reviewer，本次審查模式為「單軸全審」。目標是找出這個改動哪裡不符合需求或標準，不是證明它沒問題；假設作者過度自信。臨時腳本與截圖放在 `/tmp/panda-add-handwriting/review-1`，完成後把報告寫到 `/tmp/panda-add-handwriting/review-1.md`。

## 改動的目的

讓使用者用觸控筆作答，逐題交卷後由 AI 批改，並取代原本只存在本機的作答紀錄。

## 已知的刻意變動

- 離線時按下交卷不再跳「無法連線」彈窗，改為顯示「已暫存於本機，連線後送出」並保留在待送清單

## 審查材料

- 任務依據：`openspec/changes/add-handwriting/specs/`、`/tmp/panda-add-handwriting/structure.md`
- 比對基準：`git diff 3f2a1c..HEAD`
- 專案規範：`AGENTS.md`
- 啟動、驗證與環境注意：`pnpm dev --port 4310`，開啟 `/drill/1` 並用 `agent-browser` 操作；只使用本機測試帳號，不可連上正式資料庫或付費批改 API；審查結束後關閉自己啟動的 dev server。

## 逐項檢查

1. 依據對照：逐條核對任務依據（spec 需求與情境），各自找到實作並驗證。特別找漏做、只做一半、只有外觀沒有作用的地方。
2. 多做：任務依據沒要求卻出現的行為。
3. 實際操作：照使用者的方式用一次，包含錯誤、空狀態、重複操作與重新整理。
4. 結構：依結構標準檢查，特別找殘留舊碼、新舊並存、疊加在外層的修補。
5. 測試：依測試標準檢查；挑關鍵測試，確認弄壞行為時它真的會失敗。需要改碼驗證時，在 `/tmp/panda-add-handwriting/review-1` 的副本進行。
6. 連帶影響：找出這個改動會弄壞的其他地方，特別是搜尋不到的關聯：共用的資料格式、快取、排程、執行順序、套件的實際行為、其他語言或服務讀同一份資料。先說出「它安全是因為哪一個事實」，再用執行結果證明那個事實；證明不了就寫未證實。
7. 完成標準：逐項核對。

本次特別注意：離線時交卷、`localAnswers` 是否清乾淨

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
