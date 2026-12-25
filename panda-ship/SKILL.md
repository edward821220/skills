---
name: panda-ship
description: 負責程式碼完成後的上線最後一哩路，支援三種模式：盯 PR 到可合併（依序處理衝突、審查留言與 CI）、撰寫正式環境發布檢查與回滾計畫，以及替只能由人動手的後台與金鑰設定產生互動式 bash 精靈。使用者說「盯這個 PR」「處理 PR 衝突跟 CI」「準備上線」「寫發布與回滾計畫」「做一個設定精靈」「幫我寫 wizard」，或指定 /panda-ship 時使用。單純寫 PR 說明交 panda-docs，靜態審別人 PR 交 human-code-review。
---

# Panda Ship

把改動安全送進主線與正式環境，不可逆動作永遠交給使用者拍板。標準在 `../panda-standards/`，路徑以本檔所在目錄為準；標準檔與樣板用讀檔工具開啟，不要用 shell 切換到 skills 目錄。

# SOP

## Phase 1 -- 判斷模式並盤點現況

1. READ 讀取使用者需求與專案現況（目前分支、PR 狀態、CI 結果、部署設定，或 `.env*` 與 `.github/workflows/*`），確認本次要走「PR 護航」「正式發布守門」還是「人工操作精靈」。
2. READ 讀取 `rules/護航與發布守門判準.md`；若涉及資料庫遷移或停用舊功能，一併讀取 `../panda-standards/rules/資料遷移標準.md`；涉及金鑰與權限設定時讀取 `../panda-standards/rules/安全標準.md`。

## Phase 2 -- 依模式執行準備或處理

1. DELEGATE **PR 護航模式**：查詢目標 PR 的合併衝突、未解決審查留言與 CI 狀態，依已載入規則按「衝突 → 審查留言 → CI」順序逐項排查與處理；若需改碼修正，補跑對應檢查並提交一般 commit，絕不擅自 force-push 或按下合併。
2. WRITE **正式發布守門模式**：讀取 `templates/發布檢查與回滾計畫.md` 與 `templates/發布檢查與回滾計畫.example.md`，對照本次實測證據、功能開關、監控與遷移步驟，寫出發布與回滾計畫到 `/tmp/panda-ship-<主題>/release-plan.md`。
3. WRITE **人工操作精靈模式**：先跟使用者確認步驟順序、每個值的來源與落地目標（`.env`、GitHub secret／variable 或純人工動作）；確認後讀取 `templates/人工操作精靈.sh` 與 `templates/人工操作精靈.example.sh`，保留 `STAGES` 標記以上函式庫原封不動，只在標記下方撰寫每個階段並存到指定路徑（預設 `/tmp/panda-ship-<主題>/wizard.sh`）。

## Phase 3 -- 靜態檢查與交付

1. DELEGATE 若產出了人工操作精靈，執行 `bash -n <腳本路徑>`（環境有 `shellcheck` 時一併跑）並靜態核對每個寫入的變數名與設定檔、CI 參照完全一致；絕不自己互動執行精靈，確保機密不進對話脈絡。
2. WRITE 依模式回報清楚結論：PR 護航回報每項阻擋的處置與最新狀態；發布守門交出 GO／NO-GO 建議、計畫路徑與回滾方式；操作精靈附上執行指令與步驟清單。合併 PR、執行正式部署與跑精靈全由使用者決定。
