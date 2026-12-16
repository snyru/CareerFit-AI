# CareerFit AI — Implementation.md
V1.3 手動職缺輸入版｜2026-12-16

## 1. 技術結構
HTML / CSS / JavaScript → FastAPI / Uvicorn → PyMuPDF / HTTPX → OpenAI Responses API → Pydantic schema / Python scoring → 網頁呈現。
原訂 Flask，因目前測試環境無法安裝，採用可測試的 FastAPI，保留 Python 後端與前端獨立性。

## 2. 前端
static/index.html：首頁、分析等待、結果、面試準備。
static/style.css：黑白系統、兩欄及手機單欄 RWD、微移／淡入／score bar／題目展開，prefers-reduced-motion。
static/app.js：雙語字典、PDF 上傳及手動職缺輸入、表單、範例／正式分析、取消等待、渲染與圖表動畫。模型文字以 textContent 放入畫面，不使用 innerHTML。正式分析語言在送出時選擇。

## 3. API
GET /health：狀態，不傳金鑰。
GET /api/demo?lang=zh：固定虛構履歷與 JD，使用相同評分函數，無 API 費用。
原 POST /api/job 已移除，請求回傳 404。
POST /api/analyze：multipart PDF、職稱、職缺描述、公司、語言、存取碼及同意，先檢查權限，再擷取 PDF 文字。

## 4. AI 與評分
HTTPX 呼叫 OpenAI /v1/responses，使用 gpt-5-mini（環境變數可更換）、store=false、JSON schema strict，限制輸出 token。Pydantic 結構驗證。逐項需求必須有 JD 原文引用；不實或缺少的正向履歷證據重新標記 unknown；重複 JD 引文不重複加分。
專業技能 35%、相關經歷 25%、核心職能 20%、學歷資格 10%、加分條件 10%。
matched=1、partial=0.5、missing=0、unknown 不計；無可評估類別排除，權重正規化；揭露覆蓋率，必備條件不足獨立提示。試算範例四類符合、SQL 加分項無證據，總分 90%。

## 5. 安全與隱私
伺服器環境變數、存取碼、單程序總量限制、請求大小檢查，不永久儲存輸入、結果；不將原文寫入應用程式日誌，部署日誌配置需再檢查。輸入屬非可信資料，指示模型勿執行其中指令。固定外部 API 目的地降低 SSRF 風險，不代表已完成安全稽核。正式使用前應再強化 PDF 資源耗用及公共 API 限流。第三方資料保留另依 OpenAI 條款。

## 6. 驗證紀錄
2026-12-16：8 個 unittest 通過；node 語法檢查通過；本機 HTTP /health、首頁、兩種示範語言均回應 200。真實模型與外部職缺服務未送出請求，圖形瀏覽器缺少 Chromium binary 未驗收，公開部署未完成。

## 7. 部署
requirements.txt 與 render.yaml 定義依賴、Uvicorn 啟動指令及環境變數；GitHub Repository：https://github.com/snyru/CareerFit-AI（main）。Render 與 GitHub 連接後可由 main 分支自動部署。API 需另外設定和測試。

## V1.2 技術更新（歷史紀錄，已取消）
- 以固定網域與職缺 ID 驗證公開網址；OpenAI Responses API web_search 使用 GPT-5.4 mini，獨立於原分析模型。
- 比對搜尋來源識別碼，不符即拒絕；前端標示 AI 摘要與原始連結。
- 搜尋只傳職缺網址，不傳履歷與存取碼。

## V1.3 初版多層擷取（歷史紀錄，已取消）
公開 API 使用固定主機、路徑及輸出限制；Ashby 檢查唯一的已列出原始網址。授權 HTML 僅 exact URL allowlist，robots 保守檢查與單一 JobPosting JSON-LD，預設關閉；啟用前仍須網路層安全評估。既有 104/LinkedIn/Cake 公開搜尋路徑保持原職缺 ID 驗證。新增 4 項測試，總計 19 項。實際回傳資料測試：Ashby 8,802 字元、SmartRecruiters 1,878 字元；curl 下載後用程式解析，並非 Render 端到端驗證。測試日期 2026-12-16。

## V1.3 手動版最終實作
移除 /api/job、所有網址擷取與 Web Search 程式，移除前端模式切換、網址欄、擷取按鈕、狀態與相關樣式；保留原有 /api/analyze。擴大 JD 貼上欄，加入雙語提示。12 個現行單元及整合測試通過，包含手動欄位、空白拒絕、原網址 API 回傳 404、OpenAI 模擬分析；前端 JS 語法通過，真實 API 與瀏覽器視覺驗收待部署。
