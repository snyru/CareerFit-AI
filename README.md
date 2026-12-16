# CareerFit AI · V1.1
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
export OPENAI_MODEL=gpt-5-mini
export HOURLY_LIMIT=12
uvicorn app:app --host 127.0.0.1 --port 8000
```
依序輸入金鑰與自訂存取碼，按 Enter。環境設定不會自動讀取 .env；.env.example 只供參考。公開訪客可用範例，實際分析需要管理者提供的存取碼。OpenAI API 計費與 ChatGPT 訂閱分開，以帳戶實際條款為準。

## GitHub + Render
1. 私有 GitHub Repository：https://github.com/snyru/CareerFit-AI （main 分支）。
2. 需要在本機維護時，使用已登入的 GitHub CLI 或 GitHub Desktop 複製此 Repository。
3. 在 https://dashboard.render.com/ 選 New → Web Service，授權 GitHub repo，選 main 分支。
4. Python runtime；Build Command: pip install -r requirements.txt；Start Command: uvicorn app:app --host 0.0.0.0 --port $PORT；健康檢查 /health。也可以使用附上的 render.yaml 建立 Blueprint，檢查方案及費用再確認。
5. 在 Render 的 Environment 設 OPENAI_API_KEY、CAREERFIT_ACCESS_CODE、OPENAI_MODEL（gpt-5-mini，可改帳戶可用且支援結構化輸出的模型）、HOURLY_LIMIT（12）。不要提交秘密值；Render 方案與定價以 Dashboard 為準。
6. 部署成功後測試 Render 提供的 HTTPS 網址；啟用連線分支自動部署。正式上線前先驗證真實 API、URL 擷取、手機介面及安全限制。

## 測試
```bash
python -m unittest discover -s tests -v
node --check static/app.js
```
8 項後端測試通過（含 PDF、兩種語言範例、分數、阻擋不支援 URL、存取碼、OpenAI 模擬請求與原文證據驗證）。沒有送出真實 OpenAI API 或使用者履歷；沒有實際部署。Chromium 執行檔缺失，未完成瀏覽器視覺測試。

## 限制
- URL 擷取限 Greenhouse / Lever 公開職缺 API，其他（104、LinkedIn、Cake）手動貼上。未做外網實測。
- 僅含可擷取文字的 PDF，10 MB / 20 頁 / 18,000 字元，不支援 OCR。
- 不永久儲存履歷；第三方資料處理及保留依其政策，store=false 不等於零保留。
- 評分規則為專題初稿，未經招募驗證；原文驗證不保證 AI 所有解讀正確。
- 存取碼與單程序每小時限額為基本成本控制，公開大規模使用前應增加更完整的閘道、持久限流與成本監控。
- 字型以 Inter/Noto Sans TC 為優先，使用本機已安裝字型；未附字型檔，未安裝時退回系統字型。
- 分析輸出依送出時的語言生成；正式報告切換介面語言不會重新翻譯原文及分析內容，需重新分析。

參考：https://developers.openai.com/api/docs/guides/structured-outputs ｜ https://developers.openai.com/api/docs/models/gpt-5-mini ｜ https://render.com/docs/web-services
