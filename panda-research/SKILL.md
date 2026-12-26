---
name: panda-research
description: 針對技術選型、方案比較或陌生主題做深入研究：先鎖定問題與時效，視範圍單軌直查或平行拆題蒐集一手來源，最後交出附可點出處與未解清單的研究報告，並視需要附上簡潔配圖。使用者說「研究一下」「幫我調查」「比較這幾個方案」「查清楚業界做法」「做一份研究報告」，或指定 /panda-research 時使用。查單一已裝套件 API 請依查證官方文件規則處理，查專案重構交 panda-audit，查 bug 交 panda-fix。
---

# Panda Research

先抓一手來源，不拿二手整理當定論。標準在 `../panda-standards/`，路徑以本檔所在目錄為準。標準檔與樣板用讀檔工具開啟，腳本用絕對路徑單獨執行。

# SOP

## Phase 1 -- 界定研究問題與調查軌道

1. READ 讀取使用者問題、目前對話脈絡與相關專案資訊（如版本鎖定檔、架構文件或 ADR）；若問題其實屬於單點套件查詢、整個專案的架構盤點或 bug 排查，直接說明並建議改用對應流程。
2. READ 讀取 `rules/拆題與來源查證判準.md`；若問題涉及專案套件用法、版本升級或平台限制，一併讀取 `../panda-standards/rules/查證官方文件.md`。
3. THINK 依已載入規則鎖定核心問題、時效與版本範圍、停止條件，以及是否預計啟用 verifier；主題陌生時先跑一次快速搜尋摸底，再依已載入規則決定單軌直查或多軌平行拆題。只有真的影響方向、又查不到的範圍歧義才先問使用者。
4. WRITE 決定拆成多軌平行派工時，讀取 `../panda-standards/rules/派工與審查規則.md`，盤點本次所有預計派出的代理（每條軌的 researcher，以及是否啟用 verifier）；有任一代理尚未由使用者指定模型時，執行 `uv run <本 skill 目錄>/../panda-standards/scripts/list_paseo_profiles.py`。用一則訊息請使用者確認拆題方向、本次判為要或不要 verifier 與理由，並依已載入規則為每個未指定代理各自跳出模型選單（同時註明使用者可當場要求加開 verifier 並選定模型，亦可改選由 orchestrator 直查或縮小範圍）。收到每個預計派出代理的明確選擇前不派工，不可直接以建議選項開始。

## Phase 2 -- 蒐集並查證一手證據

1. DELEGATE 多軌派工時，依 `templates/researcher-task.md` 與 `templates/researcher-task.example.md` 為每條軌道寫任務單到 `/tmp/panda-research-<主題>/`，依使用者為各軌道選定的模型與已載入派工、拆題規則派出只讀 researcher；單軌或不派工時，由 orchestrator 依已載入規則直接查證並留存一手出處。
2. READ 回報一回來就逐份檢查證據與連結是否有效；若多數軌道已完成而單一軌道長期卡住，依已載入規則終止卡住的軌道，並把那個方向記進缺口清單。
3. DELEGATE 盤點來源衝突與關鍵缺口：只在重大缺口會動搖結論時補查一輪；依已載入規則或使用者要求需要 verifier 時，先確認 verifier 模型已由使用者明確選定——若先前尚未選定（含單軌或一般研究中途升級、或原停點漏選），先確認已讀取 `../panda-standards/rules/派工與審查規則.md`（未讀過時此時讀取）並執行 `uv run <本 skill 目錄>/../panda-standards/scripts/list_paseo_profiles.py`，依已載入規則跳出選單並停等，收到明確選擇後再派全新 verifier 查核關鍵數字與主要論點（不可直接以建議選項開始）。

## Phase 3 -- 整理報告與按需配圖

1. THINK 交叉比對各軌證據，分清已驗證事實、適用條件、來源衝突與查不到的缺口，整理出具體結論或選型建議。
2. WRITE 讀取 `templates/研究報告.md` 與 `templates/研究報告.example.md`，依骨架撰寫報告並存到 `/tmp/panda-research-<主題>/report.md`（若當前對話有 Artifact 目錄，改存該目錄）；預設不寫入專案 git。繁體中文內容依 `speak-human-tw` 原則保持自然直白，不可改動事實、數字、條件與專有名詞。
3. DELEGATE 需要替報告補上圖表時，軟體系統架構或時序互動圖交給 `archify`；其餘數據圖、時間軸、去背標註圖或概念插畫，先讀取 `rules/報告配圖判準.md`，依已載入規則產圖、驗圖並嵌入報告。純文字問題略過這一步。
4. READ 回頭核對報告中每條關鍵論斷與數字都附有本輪實際讀過的一手出處，且所有衝突與限制都留在未解區塊。

## Phase 4 -- 交付結論並銜接下一步

1. WRITE 在對話中交出重點：先給核心結論、報告位置、最重要的限制或未解項目，以及建議接手的下一步（例如交給 `clarify` 定案、`openspec-propose` 寫規格，或 `panda-docs` 補文件）。
2. WRITE 封存這次派出的所有 researcher 與 verifier，保留 `/tmp/panda-research-<主題>/` 下的報告與證據；除非使用者明確要求，不將研究檔提交進專案 repo。
