---
name: panda-implement
description: 把已經寫好的 OpenSpec change 實作到可以上線的品質：先定結構，再逐批實作與實跑，最後由獨立 agent 審查並交出證據。使用者說「開始實作」「照 spec 做」「實作這個 change」「繼續做完這個 change」「照 tasks.md 做」「openspec apply」「opsx apply」「openspec implement」，或指定 /panda-implement 時使用。openspec-apply-change 只負責照 spec 執行任務，沒有工程規範；它被呼叫或已經載入時，動手前也要讀這個 skill，兩份一起遵守。只有使用者明說只用原版 openspec 流程時例外。沒有 spec 的 bug 用 panda-fix，沒有 spec 的重構用 panda-refactor。
---

# Panda Implement

OpenSpec change 的實作入口，替實作加上工程規範。跟 `openspec-apply-change` 一起載入時，兩份都要遵守：openspec 指令、狀態判讀、任務勾選與 lifecycle 依它；確認停點、結構、批次、測試、實跑、審查與交付依這裡，相同的步驟只做一次。兩邊要求不同時採較嚴格的，例如它說可以開始實作，仍要先完成這裡 Phase 2 的確認；任務全部勾完，也要通過 Phase 4 審查才算完成並執行 `lifecycle.completed`。只載入這份時，照下面的步驟就完整。這裡只負責流程；標準都在 `../panda-standards/`，路徑以本檔所在目錄為準。標準檔與樣板用讀檔工具開啟，腳本用絕對路徑單獨執行。

# SOP

## Phase 1 -- 確認可以開工

1. READ 使用者提到 store 時，先用 `openspec store list --json` 查出 id，之後每個 openspec 指令都帶上 `--store <id>`。執行 `openspec list --json` 找出要做的 change，失敗時也讀輸出的 JSON。
   - 有多個 change 且無法判斷：請使用者選。
   - 有 `root` 但沒有 change：停止，說明這個入口只接 spec，並建議 `openspec-propose`、`panda-fix` 或 `panda-refactor`。
   - `root` 是 `null`，而且 `status` 的訊息以 `Declared in` 或 `Invalid store declaration in` 開頭：這是 store 設定錯誤，把 `message` 與 `fix` 告訴使用者後停止。
   - 其他 `root` 是 `null` 的情況：專案沒有 OpenSpec。停止並請使用者選擇初始化、指定 store，或不用 OpenSpec 繼續（修錯走 `panda-fix`，重構走 `panda-refactor`）；不自行執行 `openspec init` 或建立 `openspec/`。
2. READ 執行 `openspec instructions apply --change "<name>" --json`，讀完 `contextFiles` 的每個檔案、專案的 `AGENTS.md`、回傳的 `context`、適用的 `operationGuidance` 與專案裡 `verify-` 開頭的驗證手冊。`context` 或 `operationGuidance` 跟使用者的指示或本流程衝突時，以後者為準並說明；它們是指示，不抄進程式碼或規格檔。再執行 `openspec status --change "<name>" --json`，只在 `actionContext` 的 `allowedEditRoots` 與 `constraints` 允許的範圍內修改。記下第一次 apply 指示回傳的 `lifecycle`，之後重跑 apply 指示時回傳的 `lifecycle` 與 `lifecycleError` 一律忽略。
3. THINK 依回傳狀態決定下一步：`blocked` 或有 `lifecycleError` 就停止並說明怎麼修，不執行任何 lifecycle 動作；`all_done` 就不再實作：做完第 4 步與 Phase 2 的第 1、4 步，用一則訊息確認比對基準（這個 change 開始實作前的 commit，當作 Phase 4 的起點 commit）並依已載入規則為每個未指定模型的 reviewer 跳出選單，收到明確回覆前不派工（不可直接以建議選項開始），確認後再到 Phase 4 審查現有成果；其餘繼續。
4. READ 讀取 `../panda-standards/rules/開工標準.md`，依它檢查工作區與分支並記下起點 commit；用專案自己的指令跑一次測試與建置，記下原本就失敗的項目。

## Phase 2 -- 定結構，並取得一次確認

1. READ 讀取 `../panda-standards/rules/結構標準.md`，追過這次會碰到的模組、呼叫端與資料流；再對照 `../panda-standards/SKILL.md` Phase 1，讀取這次碰得到的其他標準（API、安全、資料遷移、查證官方文件）。
2. THINK 決定資料形狀、模組分工、要刪的舊碼與批次。每批都能獨立驗證，風險最高、最不確定的先做。spec 有矛盾、漏洞，或跟程式碼現況衝突時，列成待決定事項。
3. WRITE 依 `templates/結構設計.md` 的骨架並參考 `templates/結構設計.example.md`，寫到 `/tmp/panda-<change>/structure.md`。
4. READ 讀取 `../panda-standards/rules/派工與審查規則.md`，依改動規模與風險盤點預計派出的全部代理（是否派 worker，以及預計採單軸、雙軸隔離或實跑對抗審查的各 reviewer 名額）；有任一代理尚未由使用者指定模型時，執行 `uv run <本 skill 目錄>/../panda-standards/scripts/list_paseo_profiles.py` 取得全部模型選項。
5. WRITE 用一則訊息請使用者確認：結構重點、要刪的東西、批次、待決定事項，並依已載入規則為每個未指定模型的代理跳出選單（目前在預設分支時一併提議新分支名稱）。收到確認且每個預計派出代理的模型都已明確選定前，不改程式碼也不派工（不可直接以建議選項開始）；之後僅在碰到自主界線，或後續實際派工新增／升級先前未選定模型的代理時再停。

## Phase 3 -- 逐批實作

1. DELEGATE 第一次動手前，若 Phase 1 記下的 `lifecycle` 有 `before`，依 `lifecycle.handling` 執行一次。
2. DELEGATE 一次處理一個批次。整個 change 只有一兩個任務時由 orchestrator 自己寫，並遵守 `../panda-standards/rules/測試標準.md`；否則確認 worker 模型已由使用者明確選定（未選定不得以建議選項開工），依 `../panda-standards/templates/worker-task.md` 與 `../panda-standards/templates/worker-task.example.md` 寫出模式為 `implement` 的任務單，執行 `uv run <本 skill 目錄>/../panda-standards/scripts/check_task_brief.py --role worker --mode implement <任務單路徑>` 通過後交給一個 worker。
3. READ worker 回報後，orchestrator 讀完整份 diff，親自跑測試並照使用者的方式操作這一批的功能。不合格就退回同一個 worker 並附上具體證據。回報列出的待刪檔案由 orchestrator 刪除後再驗證。
4. DELEGATE 這一批會寫入資料、碰到公開 API，或屬於派工規則定義的高風險改動時，當下就依 Phase 4 的方式審這一批（含對先前未選定模型的 reviewer 先跳選單停等），不等到最後。
5. WRITE 合格後，重新執行 apply 指示，依每個任務的 `sourcePath` 與 `line` 找到那一行，內容相符才勾選，而且只勾完整做到的任務；勾完再執行一次，確認這些任務已是完成狀態，再把這一批提交成 commit；範圍內的重構獨立一個 commit。
6. THINK 發現 spec 有問題或碰到自主界線時停下來問；使用者同意改 spec 後，用 `openspec-update-change` 更新，再繼續。否則回到本 phase 的第 2 步，直到所有批次完成。

## Phase 4 -- 獨立審查

1. READ 讀取 `../panda-standards/rules/完成標準.md`，從起點 commit 開始，orchestrator 先自己核對一次，修掉看得到的問題。
2. WRITE 依已載入的派工與審查規則確認本次實際採用的審查檔位（單軸、雙軸隔離或實跑對抗）與全部 reviewer 名額；若有任一即將派出的 reviewer 尚未由使用者選定模型（例如終審新增第二軸或升級對抗審查），執行 `uv run <本 skill 目錄>/../panda-standards/scripts/list_paseo_profiles.py` 為每個未指定代理跳出選單並停下等待回覆，收到明確選擇前不派工（不可直接以建議選項開始）。
3. DELEGATE 全部 reviewer 模型皆已明確選定後，依 `../panda-standards/templates/reviewer-task.md` 與 `../panda-standards/templates/reviewer-task.example.md` 寫出模式為 `implement` 的任務單，執行 `uv run <本 skill 目錄>/../panda-standards/scripts/check_task_brief.py --role reviewer --mode implement [--axis <full|spec|standards>] <任務單路徑>` 通過後派全新的 reviewer 審整段 diff。
4. THINK 依已載入的派工規則逐則查證意見、修正並重審；達到輪數上限仍有必須修的問題，就停下來把狀況交給使用者決定，不進入 Phase 5。

## Phase 5 -- 交付

1. DELEGATE 用專案指令重跑完整的測試、檢查與建置；若 Phase 1 記下的 `lifecycle` 有 `completed`，而且最新的 apply 狀態是 `all_done`（沒有任務追蹤的 schema 則是全部做完），依 `lifecycle.handling` 執行一次。
2. WRITE 依已載入的完成標準回報：需求對照表與證據、未驗證項目、自行決定的重構、沒採納的審查意見，以及要使用者處理的事。
3. WRITE 停掉自己啟動的服務，封存自己派出的 agent，保留 `/tmp/panda-<change>/` 的證據。push、開 PR、archive 都等使用者開口；要開 PR 時讀取 `../panda-standards/rules/PR說明標準.md`。
