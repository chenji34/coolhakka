# 客語微光 Hakka Glimmer

給台北都會客家人的五分鐘客語微學習 Web App。支援四縣腔／海陸腔切換、生活情境短課與雙題測驗、瀏覽器錄音、AI 對話教練、文化牆、每日打卡與連續天數。手機優先排版，可安裝為 PWA（基本離線快取）。

## 本機啟動

需求：Python 3.10 以上。Windows PowerShell：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

開啟 http://127.0.0.1:5000 。資料庫 `hakka_glimmer.db` 會在首次啟動時建立，包含 3 堂課、4 則示範貼文及打卡表。需要持久保存打卡與貼文時，請將資料庫放在持久磁碟。

## 外部語音與 AI 服務

沒有 API 金鑰時，教練和錄音流程使用內建示範回覆及示範辨識文字，整個 App 仍可立即試用。瀏覽器端使用 `getUserMedia`、MediaRecorder；須使用 localhost 或 HTTPS，並由使用者明確授權麥克風。錄音會轉成 base64 送至 Flask API；示範模式不會將音訊送到外部。請勿在前端 JavaScript 放 API 金鑰。

### Gemini 對話回饋

設定 `GEMINI_API_KEY` 後，後端使用 Gemini `generateContent` REST API，要求簡短、繁體中文、溫和的詞彙或發音建議。API 不可用時回傳溫和的降級提示。可在本機設定：

```powershell
$env:GEMINI_API_KEY="你的金鑰"
python app.py
```

### GoHakka ASR

設定 `GOHAKKA_API_URL` 與 `GOHAKKA_API_TOKEN` 後，後端以 Bearer token 呼叫設定的 ASR URL，送出 JSON `{ "audio_base64": "...", "accent": "四縣腔" }`，預期回應包含 `{ "transcript": "...", "confidence": 0.9 }`。GoHakka 各帳戶的 URL、欄位或音訊格式可能不同；請依服務商文件調整 `app.py` 的 `call_gohakka_asr()` payload 與回應對應。沒有兩項設定時自動回到內建模擬辨識。

### TTS

目前「聽聽看」會模擬播放進度，並以瀏覽器 `speechSynthesis` 播放華語對照句，避免把合成華語誤認為客語發音。可將選定的客語 TTS 供應商串接到後端，加入 `POST /api/tts`，回傳音訊 URL 或音訊資料，再讓前端播放。音檔播放元件已留在 `playPhrase()`。

## API

| Method | Path | 用途 |
|---|---|---|
| GET | `/api/health` | 健康檢查 |
| GET | `/api/lessons?accent=sixian\|hailu` | 微學習課程、對照句與測驗 |
| POST | `/api/coach` | 對話回饋；JSON `message`, `role`, `accent`，或 `audio_base64` |
| GET / POST / DELETE | `/api/wall`、`/api/wall/<id>` | 潮流牆貼文讀取、建立、刪除 |
| GET / POST | `/api/checkins` | 學習連續天數及每日打卡 |

貼文建立 JSON 範例：`{"author":"微光旅人","content":"今天練了三句客語！"}`。打卡每日以日期唯一，重複送出不會增加重複資料。

## 推送 GitHub

在專案資料夾執行（先在 GitHub 建立空白 repository，再換成自己的 URL）：

```powershell
git init
git add .
git commit -m "Build Hakka Glimmer learning app"
git branch -M main
git remote add origin https://github.com/你的帳號/hakka-glimmer.git
git push -u origin main
```

確認不要提交 `.env`、API 金鑰或 SQLite 資料庫；`.gitignore` 已排除這些檔案。

## 部署到 Render

1. 登入 Render，選 **New → Blueprint**，連結 GitHub repository，Render 會讀取 `render.yaml` 建立 Web Service 和 1 GB 持久磁碟。
2. 確認環境變數 `DATABASE_PATH=/var/data/hakka_glimmer.db`。在 Render Environment 設定可選的 `GEMINI_API_KEY`、`GOHAKKA_API_URL`、`GOHAKKA_API_TOKEN`；留白時使用展示模式。
3. 部署完成後開啟 Render 提供的 `https://...onrender.com` 網址，並確認 `/api/health` 回傳 `{"status":"ok"...}`。麥克風僅能在 HTTPS 或 localhost 使用。

Render 免費方案的可用性、持久磁碟資格與價格會依 Render 當期方案而異；若沒有磁碟，重啟或重新部署可能使 SQLite 資料重置。正式使用建議選擇支援持久磁碟的方案或改用託管 PostgreSQL。此專案 SQLite 適合單一服務實例；多個 worker 可共用掛載磁碟，但大量併發寫入時應改用 PostgreSQL。

## PWA

`manifest.json`、service worker 與安裝用 metadata 已附上。可透過 HTTPS 安裝；此簡易快取會保留核心介面資源，API 仍需要連線。Tailwind、Font Awesome 和 Google Fonts 使用 CDN，離線首次載入時可能無法取得。
