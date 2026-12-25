---
name: panda-implement
description: 把已經寫好的 OpenSpec change 實作到可以上線的品質：先定結構，再逐批實作與實跑，最後由獨立 agent 審查並交出證據。使用者說「開始實作」「照 spec 做」「實作這個 change」「繼續做完這個 change」「照 tasks.md 做」，或指定 /panda-implement 時使用，優先於 openspec-apply-change。沒有 spec 的 bug 用 panda-fix，沒有 spec 的重構用 panda-refactor。
---

# Panda Implement

OpenSpec change 的實作入口。這裡只負責流程；標準都在 `../panda-standards/`，路徑以本檔所在目錄為準。標準檔與樣板用讀檔工具開啟，腳本用絕對路徑單獨執行。

# SOP

## Phase 1 -- 確認可以開工

1. READ 執行 `openspec list --json` 確認專案有 OpenSpec 與要做的 change；有多個且無法判斷時請使用者選。沒有 change 就停止，說明這個入口只接 spec，並建議 `openspec-propose`、`panda-fix` 或 `panda-refactor`。
2. READ 執行 `openspec instructions apply --change "<name>" --json`，讀完 `contextFiles` 的每個檔案、專案的 `AGENTS.md`、`context` 與專案裡 `verify-` 開頭的驗證手冊。使用者指定 store 時，每個 openspec 指令都帶上 `--store <id>`。
3. THINK 依回傳狀態決定下一步：`blocked` 或有 `lifecycleError` 就停止並說明怎麼修；`all_done` 就跳到 Phase 4 審查現有成果；其餘繼續。
4. READ 讀取 `../panda-standards/rules/開工標準.md`，依它檢查工作區與分支並記下起點 commit；用專案自己的指令跑一次測試與建置，記下原本就失敗的項目。

## Phase 2 -- 定結構，並取得一次確認

1. READ 讀取 `../panda-standards/rules/結構標準.md`，追過這次會碰到的模組、呼叫端與資料流；再對照 `../panda-standards/SKILL.md` Phase 1，讀取這次碰得到的其他標準（API、安全、資料遷移、查證官方文件）。
2. THINK 決定資料形狀、模組分工、要刪的舊碼與批次。每批都能獨立驗證，風險最高、最不確定的先做。spec 有矛盾、漏洞，或跟程式碼現況衝突時，列成待決定事項。
3. WRITE 依 `templates/結構設計.md` 的骨架並參考 `templates/結構設計.example.md`，寫到 `/tmp/panda-<change>/structure.md`。
4. READ 讀取 `../panda-standards/rules/派工與審查規則.md`，並執行 `uv run <本 skill 目錄>/../panda-standards/scripts/list_paseo_profiles.py` 取得模型選項。
5. WRITE 用一則訊息請使用者確認：結構重點、要刪的東西、批次、待決定事項、寫手與審查的模型。目前在預設分支時，一併提議新分支名稱。收到確認前不改程式碼。這是固定的唯一停點，之後只有碰到自主界線才再停。

## Phase 3 -- 逐批實作

1. DELEGATE 第一次動手前，若 apply 指示有 `lifecycle.before`，依 `lifecycle.handling` 執行一次。
2. DELEGATE 一次處理一個批次。整個 change 只有一兩個任務時由主導自己寫，並遵守 `../panda-standards/rules/測試標準.md`；否則依 `../panda-standards/templates/寫手任務單.md` 與 `../panda-standards/templates/寫手任務單.example.md` 寫任務單，交給一個寫手。
3. READ 寫手回報後，主導讀完整份 diff，親自跑測試並照使用者的方式操作這一批的功能。不合格就退回同一個寫手並附上具體證據。回報列出的待刪檔案由主導刪除後再驗證。
4. DELEGATE 這一批屬於派工規則定義的高風險改動時，當下就依 Phase 4 的方式審這一批，不等到最後。
5. WRITE 合格後，重新執行 apply 指示確認任務位置，只勾選完整做到的任務，再把這一批提交成 commit；範圍內的重構獨立一個 commit。
6. THINK 發現 spec 有問題或碰到自主界線時停下來問；使用者同意改 spec 後，用 `openspec-update-change` 更新，再繼續。否則回到本 phase 的第 2 步，直到所有批次完成。

## Phase 4 -- 獨立審查

1. READ 讀取 `../panda-standards/rules/完成標準.md`，從起點 commit 開始，主導先自己核對一次，修掉看得到的問題。
2. DELEGATE 依已載入的派工與審查規則決定單軸、雙軸隔離（中大型 change 預設）或實跑對抗審查，依 `../panda-standards/templates/審查任務單.md` 與 `../panda-standards/templates/審查任務單.example.md` 寫任務單，派全新的審查者審整段 diff。
3. THINK 依已載入的派工規則逐則查證意見、修正並重審；達到輪數上限仍有必須修的問題，就把狀況交給使用者決定。

## Phase 5 -- 交付

1. DELEGATE 用專案指令重跑完整的測試、檢查與建置；若有 `lifecycle.completed` 且任務全部完成，依 `lifecycle.handling` 執行一次。
2. WRITE 依已載入的完成標準回報：需求對照表與證據、未驗證項目、自行決定的重構、沒採納的審查意見，以及要使用者處理的事。
3. WRITE 停掉自己啟動的服務，封存自己派出的 agent，保留 `/tmp/panda-<change>/` 的證據。push、開 PR、archive 都等使用者開口；要開 PR 時讀取 `../panda-standards/rules/PR說明標準.md`。
