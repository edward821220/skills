---
name: clarify
description: 用反覆訪談跟使用者達成共識（討論需求或 change 設計時優先於 openspec-explore），避免 AI 以腦補方式補完需求。使用者不確定怎麼做、想確認自己的做法有沒有想清楚，或要反覆討論找出 spec 的問題並改善時使用；使用者說「訪談我」「問我」「grill me」「幫我想清楚」「挑戰這個做法」「檢查這份 spec」，要把問題整理成問卷給別人填，或指定 /clarify 時也使用。其他 skill 遇到需求缺漏、矛盾或未拍板的決策時，也可呼叫它做簡短澄清，並指定優先提問面向與是否詳記問答紀錄。
---

# Clarify

有兩種模式：**簡短澄清**是其他 skill 做到一半缺少決策時呼叫，快速補齊缺口後交還；**深度訪談**是使用者想討論、檢查或挑戰某件事，談到雙方有共識為止。決策永遠由使用者拍板，查得到的事實由 AI 自己查。

# SOP

## Phase 1 -- 判斷模式並收斂缺口

1. READ 讀取使用者需求、呼叫者 skill 指示、目前上下文與既有產物，確認本次要澄清的主題、決策邊界、指定提問面向與是否詳記問答紀錄。使用者想討論、檢查或挑戰某件事，就用深度訪談，經由 `panda` 轉交也一樣；其他 skill 做到一半缺少決策才呼叫時，用簡短澄清。
2. READ 讀取 `rules/盤點高影響需求缺口與提問排序判準.md`；深度訪談再讀取 `rules/三種情境的深度訪談判準.md`，並判斷屬於哪一種情境；談的是軟體專案設計或詞彙定義時，再讀取 `rules/領域詞彙與決策記錄判準.md`；要檢查的 spec 或做法包含 API 時，再讀取 `../panda-standards/rules/API設計標準.md`；碰到權限、個資、金流時讀取 `../panda-standards/rules/安全標準.md`；會改變已儲存的資料時讀取 `../panda-standards/rules/資料遷移標準.md`。
3. DELEGATE 能從程式碼、文件、對話紀錄或網路查到的事實先自己查完，不拿來問使用者。
4. THINK 依已載入規則盤點缺漏、矛盾、模糊與未拍板的決策，選出這一輪要問的題目。深度訪談的第一則訊息要先用一句話說明目前的理解、把握程度與還缺什麼。

## Phase 2 -- 提問

1. WRITE 讀取 `rules/Context與選項題撰寫判準.md` 後輸出本輪問題。環境支援 Paseo inline UI 時，依同樣的內容用卡片與按鈕呈現；不支援時，讀取 `templates/clarify-question-round.md` 與 `templates/clarify-question-round.example.md`，依骨架輸出 Markdown。
2. WRITE 答案在別人手上，或使用者要求做問卷時，讀取 `rules/轉成問卷的判準.md`，再依 `templates/questionnaire.md` 的骨架並參考 `templates/questionnaire.example.md` 寫出問卷。使用者只要問卷時，交付後結束。
3. READ 未收到回答前停止，不自行假設答案。

## Phase 3 -- 依回答續問或收斂

1. THINK 整理已拍板的決策、尚未解決的缺口、新浮現的限制，以及因為這次回答而改變的問題；回答與先前的決定、詞彙定義或程式碼現況矛盾時，下一輪先問清楚。若有新拍板的領域名詞且經使用者同意，依已載入規則優先更新專案既有的詞彙定義文件，都沒有時才建立預設 `GLOSSARY.md`。
2. WRITE 若呼叫者要求詳記問答紀錄，讀取 `templates/clarify-log.md` 與 `templates/clarify-log.example.md`，依骨架更新本輪問答紀錄。
3. THINK 依已載入規則判斷要不要繼續：需要就回到 Phase 1 的第 3 步（若新浮現 API、權限個資金流或資料遷移面向，先補讀 Phase 1 第 2 步對應標準）；達到停止條件就往下。

## Phase 4 -- 交付共識

1. WRITE 簡短澄清：輸出已確認的決策、使用者補充與剩餘風險，交還呼叫者 skill 繼續；若前面有詳記問答紀錄，一併更新最終決策與待決項。
2. WRITE 深度訪談：依已載入規則重述共識，請使用者明確確認；有修正就改完再確認一次。
3. WRITE 深度訪談確認後：談的是 spec 就把結論改進 spec，OpenSpec change 使用 `openspec-update-change`；其他情況不另外存檔，使用者要求記錄時才寫。接著說明可行的下一步並停止，不自行開始實作。
