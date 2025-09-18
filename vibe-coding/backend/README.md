# Lawier AI 候補名單後端服務

這是一個基於 Flask 的候補名單管理系統，用於收集和管理 Lawier AI 的潛在用戶資訊。

## 🚀 快速開始

### 1. 安裝依賴

```bash
cd backend
pip install -r requirements.txt
```

### 2. 啟動服務

```bash
python run.py
```

或者直接運行：

```bash
python app.py
```

### 3. 訪問服務

- **候補名單頁面**: http://localhost:5000
- **管理後台**: http://localhost:5000/admin
- **API 文檔**: 見下方 API 端點說明

## 📊 功能特色

### 候補名單功能
- ✅ 用戶註冊（姓名、郵箱、職業、公司、興趣）
- ✅ 電子郵件格式驗證
- ✅ 重複郵箱檢查
- ✅ 自動生成優惠碼
- ✅ 實時統計更新

### 管理功能
- ✅ 用戶列表查看
- ✅ 分頁顯示
- ✅ 統計資訊儀表板
- ✅ CSV 匯出功能
- ✅ 按職業分類統計

### 技術特色
- ✅ SQLite 資料庫
- ✅ RESTful API 設計
- ✅ CORS 跨域支援
- ✅ 錯誤處理機制
- ✅ 響應式管理介面

## 🔌 API 端點

### 獲取統計資訊
```http
GET /api/waitlist/stats
```

**回應範例:**
```json
{
  "success": true,
  "data": {
    "total_count": 150,
    "today_count": 5,
    "profession_stats": {
      "執業律師": 45,
      "法學院學生": 30,
      "法務人員": 25
    }
  }
}
```

### 加入候補名單
```http
POST /api/waitlist/join
Content-Type: application/json

{
  "name": "張三",
  "email": "zhang@example.com",
  "profession": "執業律師",
  "company": "某某律師事務所",
  "interest": "合約審查功能"
}
```

**回應範例:**
```json
{
  "success": true,
  "message": "感謝您的加入，張三！",
  "data": {
    "user_id": 123,
    "discount_code": "LAWIER1234",
    "email": "zhang@example.com"
  }
}
```

### 獲取用戶列表
```http
GET /api/waitlist/users?page=1&per_page=20
```

### 匯出 CSV
```http
GET /api/waitlist/export
```

## ✉️ 自動寄信：監看 Google 表單匯出檔

若您使用 Google 表單，並將回覆自動匯出到 Google 試算表，再定期下載為 CSV 或 XLSX 檔到本機/伺服器路徑，本專案提供 `auto_mailer.py` 可自動偵測新行並從 Gmail SMTP 寄出通知。

### 1) 設定 Gmail SMTP（建議使用應用程式密碼）

請於系統環境變數設定（或 `.env`）：

```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=你的Gmail地址
SMTP_PASSWORD=你的應用程式密碼
SMTP_USE_TLS=true
SMTP_FROM=你的發信顯示地址（可與 USERNAME 相同）
```

說明：
- 使用 Gmail 時需啟用兩步驗證，並建立「應用程式密碼」。
- 不建議使用一般帳密；請參考 Gmail 說明文件建立 app password。

### 2) 準備匯出檔格式

支援 `.csv` 或 `.xlsx`，至少包含欄位：
- `email` 或 `電子郵件`
- `name` 或 `姓名`（可選）

### 3) 啟動自動監看

```bash
cd backend
python auto_mailer.py --file "/absolute/path/to/replies.csv" --interval 30
```

參數：
- `--file`：匯出檔的絕對路徑（.csv 或 .xlsx）
- `--interval`：輪詢秒數，預設 30 秒
- `--dry-run`：僅顯示將寄送對象，不實際發信

狀態記錄：
- 工具會在相同目錄產生 `replies.csv.state.json` 用以記錄上次已處理行數與檔案修改時間。

### 4) 範例（乾跑模式）

```bash
python auto_mailer.py --file "/Users/you/Downloads/form_replies.xlsx" --dry-run
```

看到輸出 `[DRY-RUN] Would send to ...` 即代表偵測到新資料。

## 🗄️ 資料庫結構

### waitlist_users 表
| 欄位 | 類型 | 說明 |
|------|------|------|
| id | INTEGER | 主鍵 |
| name | TEXT | 姓名 |
| email | TEXT | 電子郵件（唯一） |
| profession | TEXT | 職業身份 |
| company | TEXT | 公司/事務所 |
| interest | TEXT | 感興趣的功能 |
| discount_code | TEXT | 優惠碼（唯一） |
| join_date | TIMESTAMP | 加入日期 |
| is_verified | BOOLEAN | 是否驗證 |
| email_sent | BOOLEAN | 是否已發送郵件 |

## 🔧 環境變數

### 郵件通知（可選）

若要在考生名單匯入後自動寄送批改提醒，請設定 SMTP：

```
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=your_username
SMTP_PASSWORD=your_password
SMTP_USE_TLS=true
SMTP_FROM=notify@example.com
```

未設定時，系統會略過寄信（不報錯）。

### 批改工讀生對應

於 `backend/graders.json` 設定考科對應工讀生 email：

```json
{
  "國文": ["grader_chinese@example.com"],
  "英文": ["grader_english@example.com"]
}
```

### 匯入考生名單並通知批改

新增 API：

```http
POST /api/exams/import
```

支援兩種上傳方式：

- multipart/form-data：欄位名 `file`，上傳 `.csv` 或 `.xlsx`
- JSON：提供 `base64_csv` 字串（僅 CSV）

CSV 欄位需包含：`name,email,subject`（或 `姓名,電子郵件,考科`）。

成功時回應包含每個考科是否已通知對應工讀生：

```json
{
  "success": true,
  "data": {
    "total_records": 12,
    "subjects": ["國文", "英文"],
    "notify_results": {
      "國文": {"notified": true, "count": 7, "graders": ["grader_chinese@example.com"]},
      "英文": {"notified": false, "reason": "無對應工讀生"}
    }
  }
}
```

| 變數名 | 預設值 | 說明 |
|--------|--------|------|
| HOST | 0.0.0.0 | 服務主機 |
| PORT | 5000 | 服務端口 |
| DEBUG | True | 除錯模式 |

## 📱 前端整合

### 更新 API 基礎 URL

在 `lawier-ai-waitlist.html` 中修改：

```javascript
const API_BASE_URL = 'http://your-domain.com/api';
```

### 部署到生產環境

1. **使用 Gunicorn**:
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

2. **使用 Docker**:
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python", "run.py"]
```

3. **使用 Nginx 反向代理**:
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 🔒 安全建議

1. **生產環境設定**:
   - 關閉 DEBUG 模式
   - 使用 HTTPS
   - 設定適當的 CORS 政策

2. **資料庫安全**:
   - 定期備份資料庫
   - 考慮使用 PostgreSQL 或 MySQL

3. **API 安全**:
   - 添加 API 金鑰驗證
   - 實施速率限制
   - 添加日誌記錄

## 🐛 故障排除

### 常見問題

1. **端口被佔用**:
```bash
lsof -i :5000
kill -9 <PID>
```

2. **資料庫權限問題**:
```bash
chmod 664 waitlist.db
```

3. **CORS 錯誤**:
確保 Flask-CORS 已正確安裝和配置

## 📞 支援

如有問題，請檢查：
1. Python 版本 (建議 3.7+)
2. 依賴套件是否正確安裝
3. 資料庫檔案權限
4. 網路連線狀態
