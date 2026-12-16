# CareerFit AI · V1.2.2
AI 履歷與職缺匹配分析系統｜Python & GenAI 期末專題

以求職者自助分析為定位；PDF 履歷、目標職缺、OpenAI 結構化分析、Python 加權分數、改善建議及個人化面試題目。黑白極簡、中英雙語、微互動。分數不是錄取機率。

## 立即啟動（Mac / Linux）
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 8000
```
開啟 http://127.0.0.1:8000，點選「體驗範例分析」即可無須 API 金鑰試用。Windows PowerShell 啟用環境使用 .venv\Scripts\Activate.ps1。

## 正式分析
在 OpenAI API 平台 https://platform.openai.com/api-keys 建立專案金鑰，確認 API 帳單及用量限制。不要把金鑰貼到對話、程式碼或 GitHub。
本機執行前在終端機安全設定環境變數：
```bash
read -s OPENAI_API_KEY; export OPENAI_API_KEY
read -s CAREERFIT_ACCESS_CODE; export CAREERFIT_ACCESS_CODE
export OPENAI_MODEL=gpt-5.4-mini
export HOURLY_LIMIT=12
uvicorn app:app --host 127.0.0.1 --port 8000
```
依序輸入金鑰與自訂存取碼，按 Enter。環境設定不會自動讀取 .env；.env.example 只供參考。公開訪客可用範例，實際分析需要管理者提供的存取碼。OpenAI API 計費與 ChatGPT 訂閱分開，以帳戶實際條款為準。

## GitHub + Render
1. 私有 GitHub Repository：https://github.com/snyru/CareerFit-AI （main 分支）。
2. 需要在本機維護時，使用已登入的 GitHub CLI 或 GitHub Desktop 複製此 Repository。
3. 在 https://dashboard.render.com/ 選 New → Web Service，授權 GitHub repo，選 main 分支。
4. Python runtime；Build Command: pip install -r requirements.txt；Start Command: uvicorn app:app --host 0.0.0.0 --port $PORT；健康檢查 /health。也可以使用附上的 render.yaml 建立 Blueprint，檢查方案及費用再確認。
5. 在 Render 的 Environment 設 OPENAI_API_KEY、CAREERFIT_ACCESS_CODE、OPENAI_MODEL（gpt-5.4-mini，可改帳戶可用且支援結構化輸出的模型）、HOURLY_LIMIT（12）。不要提交秘密值；Render 方案與定價以 Dashboard 為準。
6. 部署成功後測試 Render 提供的 HTTPS 網址；啟用連線分支自動部署。正式上線前先驗證真實 API、URL 擷取、手機介面及安全限制。

## 測試
```bash
python -m unittest discover -s tests -v
node --check static/app.js
```
15 項後端測試通過（含 PDF、兩種語言範例、分數、阻擋不支援 URL、存取碼、OpenAI 模擬請求與原文證據驗證）。V1.2.1 已完成真實 API 呼叫；V1.2.2 的新評分邏輯以本地模擬測試驗證，待正式使用者驗收。Chromium 執行檔缺失，未完成瀏覽器視覺測試。

## 限制
- Greenhouse / Lever 使用公開 API；104、LinkedIn、Cake 使用 OpenAI Web Search 嘗試搜尋公開索引，非直接爬蟲。僅接受原職缺 ID 出現在搜尋來源的結果；填入的是 AI 摘要，請核對原頁。登入、過期、未索引或內容不足的職缺請手動貼上。真實搜尋尚待使用者驗證。
- 搜尋使用獨立模型 OPENAI_SEARCH_MODEL（預設 gpt-5.4-mini），每次最多 2 次工具呼叫，與正式分析共用存取碼和每小時 12 次請求限制；搜尋另計 API 費用。
- 僅含可擷取文字的 PDF，10 MB / 20 頁 / 18,000 字元，不支援 OCR。
- 不永久儲存履歷；第三方資料處理及保留依其政策，store=false 不等於零保留。
- 評分規則為專題初稿，未經招募驗證；原文驗證不保證 AI 所有解讀正確。
- 存取碼與單程序每小時限額為基本成本控制，公開大規模使用前應增加更完整的閘道、持久限流與成本監控。
- 字型以 Inter/Noto Sans TC 為優先，使用本機已安裝字型；未附字型檔，未安裝時退回系統字型。
- 分析輸出依送出時的語言生成；正式報告切換介面語言不會重新翻譯原文及分析內容，需重新分析。

參考：https://developers.openai.com/api/docs/guides/structured-outputs ｜ https://developers.openai.com/api/docs/models/gpt-5.4-mini ｜ https://render.com/docs/web-services

## V1.2.2 評分改善
以職缺 J 編號及履歷 R 編號對應原文段落，後端還原引用文字，並提供全半形及排版空白的比對備援。無法驗證的職缺條件列入覆蓋率分母；正向履歷證據不足仍為 unknown，而非任意給分。分數僅代表已有效評估條件，不是錄取機率。

## V1.3（本地驗證，尚未部署）
- 公開職缺 API：Greenhouse、Lever、新增 Ashby、SmartRecruiters。Ashby 依原始網址比對唯一已列出職缺，不以相似職缺替代；超過原有 18,000 字元限制則提示手動輸入。
- 可選的授權網頁結構化 JobPosting JSON-LD：預設停用；只有管理者確認發布者允許、並將完整無查詢字串 HTTPS 網址放入 APPROVED_JOB_URLS（空白分隔）才可啟用。拒絕任意網址、私人網路位址、跳轉、robots 禁止及多筆 JobPosting。此功能未做真實授權網站驗證；DNS 預檢並非固定連線 IP，若將來對外啟用須再做網路層隔離及安全驗證。
- 104、LinkedIn、Cake 維持既有 OpenAI 公開搜尋與精確職缺 ID 驗證，不直接請求其內部 API 或繞過存取限制。無法驗證時手動貼上。104 可透過官方 robots.txt 所列 [爬蟲權限申請](https://forms.cloud.microsoft/r/Zim6WH7i7U) 洽詢。
- 2026-12-16 測試：19 項本地後端測試、前端 JS 語法檢查；Ashby、SmartRecruiters 的實際公開 HTTP API 回傳以 curl 取得後成功通過同一個後端解析器。尚未以 Render 環境或本地 OpenAI 真實金鑰重測整條流程。
- API 文件：https://developers.ashbyhq.com/docs/public-job-posting-api 、https://developers.smartrecruiters.com/reference/v1getposting
