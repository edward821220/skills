---
name: panda-explore
description: 唯讀搞懂既有程式碼與改動風險，支援三種探索：模組怎麼跑（How）、當初為什麼這樣寫（Why），以及改下去會波及哪裡並實跑證明安全前提（Blast Radius）。使用者說「這段怎麼跑」「幫我導讀這個模組」「為什麼當初這樣寫」「改這個會炸哪裡」「查爆炸半徑」，或指定 /panda-explore 時使用。找整個專案重構候選交 panda-audit，排查壞掉或變慢交 panda-fix，查外部技術選型交 panda-research。
---

# Panda Explore

先看程式碼、紀錄與實跑證據，不靠印象猜測，也不更動專案程式碼。標準檔用讀檔工具開啟，不要用 shell 切換到 skills 目錄。

# SOP

## Phase 1 -- 判斷探索軌道與鎖定範圍

1. READ 讀取使用者問題、目前對話脈絡與指定範圍（模組、檔案、commit、branch 或 PR diff）；若問題其實屬於全專案重構盤點、修 bug 或外部技術研究，直接說明並建議改用對應流程。
2. READ 讀取 `rules/三軌探索與爆炸半徑判準.md`，判斷這次要走「導讀怎麼跑（How）」「追歷史原因（Why）」或「評估爆炸半徑（Blast Radius）」（需要時可先查怎麼跑再追歷史）。

## Phase 2 -- 蒐集結構、紀錄與實跑證據

1. DELEGATE 優先使用程式碼圖譜工具（如 `codebase-memory-mcp`）快速定位呼叫鏈與模組邊界，再直接讀原始碼核對；追歷史原因時同步查 `git log`、commit 訊息、PR 討論與 ADR。
2. DELEGATE 評估爆炸半徑時，依已載入規則追出搜尋工具抓不到的隱性關聯，鎖定改動安全所依賴的核心事實，並在 `/tmp/panda-explore-<主題>/` 執行最小腳本或測試實跑證明；全程不修改任何專案檔案。

## Phase 3 -- 交出分級結論並維持工作區乾淨

1. THINK 依已載入規則整理結果，分清已查證事實、合理推論、紀錄空白，以及每個安全前提驗證到哪一級；若流程或依賴用圖比文字清楚，視需要交給 `archify` 產圖。
2. WRITE 依對應軌道輸出精簡回報並附上 `檔案:行號` 或 commit／PR 出處，中文依 `speak-human-tw` 保持自然直白；確認專案 `git status` 未被改動後結束。
