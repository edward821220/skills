---
role: scanner
base_rule: /Users/edward/.agents/skills/panda-standards/rules/子代理通用準則.md
core_standards:
  - /Users/edward/.agents/skills/panda-audit/rules/掃描與候選判準.md
  - /Users/edward/.agents/skills/panda-standards/rules/結構標準.md
---

# scanner-task：第 3 區，批改與作答

開工前請先完整閱讀並遵守上方 frontmatter 指定的 `base_rule` 與 `core_standards`。你負責掃描專案的其中一區，找出值得重構的結構問題，全程只讀不改，完成後把報告寫到 `/tmp/panda-audit-ultralearning/area-3.md`。

## 範圍

- 專案：`/Users/edward/Desktop/ultralearning`
- 這一區：`src/features/drill/`、`src/server/grading/`
- 完整檔案清單：`/tmp/panda-audit-ultralearning/area-3.json`
- 規模：86 個檔案，21,400 行
- 近期最常改的檔案：`src/server/grading/grade.ts`（31 次，9 次修 bug）、`src/features/drill/state.ts`（24 次，6 次修 bug）

可以讀其他區來確認呼叫端，但只回報這一區的問題。

## 開始前先讀

- 專案規範與已決定的事：`AGENTS.md` 的 Architectural Decisions；`docs/STORAGE_STRATEGY.md` 已決定作答先存本機再同步

## 使用者在意的事

新增題型時常常漏改地方。

## 報告格式

1. 涵蓋範圍：每個模組標記細讀、看過或未看，未看的寫原因
2. 候選：依判準寫出位置、代價、做法與會消失什麼、影響範圍、風險
3. 這一區擁有的概念：領域概念、核心型別、共用工具各在哪個檔案，每項一行
4. 順帶發現：bug、安全或效能疑點，只寫檔案、行號與懷疑的理由，不做實驗
5. 不確定的地方：需要 orchestrator 確認什麼

沒有值得列的候選就直說，不要湊數。
