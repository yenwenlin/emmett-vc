# Lawier AI 候補名單系統部署指南

## 🎯 系統架構

```
前端 (HTML/JS) ←→ Python Flask API ←→ SQLite 資料庫
     ↓
候補名單頁面    後端服務 (port 5000)    用戶資料存儲
```

## 🚀 快速部署

### 1. 啟動後端服務

```bash
# 進入後端目錄
cd backend

# 安裝依賴
pip install -r requirements.txt

# 啟動服務
python run.py
```

### 2. 測試系統

```bash
# 在專案根目錄執行測試
python test_integration.py
```

### 3. 訪問頁面

- **候補名單頁面**: http://localhost:5000
- **管理後台**: http://localhost:5000/admin

## 🔧 詳細配置

### 環境變數設定

創建 `.env` 檔案：

```bash
# 後端配置
HOST=0.0.0.0
PORT=5000
DEBUG=False

# 資料庫配置
DATABASE_URL=sqlite:///waitlist.db

# 郵件配置（可選）
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASS=your-app-password
```

### 生產環境部署

#### 方案 1: 使用 Gunicorn

```bash
# 安裝 Gunicorn
pip install gunicorn

# 啟動服務
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

#### 方案 2: 使用 Docker

創建 `Dockerfile`：

```dockerfile
FROM python:3.9-slim

WORKDIR /app

# 安裝系統依賴
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 複製需求檔案
COPY requirements.txt .

# 安裝 Python 依賴
RUN pip install --no-cache-dir -r requirements.txt

# 複製應用程式碼
COPY . .

# 創建非 root 用戶
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# 暴露端口
EXPOSE 5000

# 啟動命令
CMD ["python", "run.py"]
```

構建和運行：

```bash
# 構建映像
docker build -t lawier-ai-waitlist .

# 運行容器
docker run -p 5000:5000 -v $(pwd)/waitlist.db:/app/waitlist.db lawier-ai-waitlist
```

#### 方案 3: 使用 Nginx + Gunicorn

1. **安裝 Nginx**:
```bash
sudo apt update
sudo apt install nginx
```

2. **配置 Nginx**:
創建 `/etc/nginx/sites-available/lawier-ai`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # 靜態檔案
    location /static {
        alias /path/to/your/static/files;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

3. **啟用站點**:
```bash
sudo ln -s /etc/nginx/sites-available/lawier-ai /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## 📊 資料庫管理

### 備份資料庫

```bash
# 備份 SQLite 資料庫
cp backend/waitlist.db backup/waitlist_$(date +%Y%m%d_%H%M%S).db
```

### 遷移到 PostgreSQL

1. **安裝 PostgreSQL 依賴**:
```bash
pip install psycopg2-binary
```

2. **修改資料庫配置**:
```python
# 在 app.py 中修改資料庫連接
import os
from sqlalchemy import create_engine

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///waitlist.db')
engine = create_engine(DATABASE_URL)
```

3. **創建 PostgreSQL 表**:
```sql
CREATE TABLE waitlist_users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    profession VARCHAR(100) NOT NULL,
    company VARCHAR(255),
    interest TEXT,
    discount_code VARCHAR(20) UNIQUE NOT NULL,
    join_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_verified BOOLEAN DEFAULT FALSE,
    email_sent BOOLEAN DEFAULT FALSE
);
```

## 🔒 安全配置

### 1. HTTPS 設定

使用 Let's Encrypt 免費 SSL 證書：

```bash
# 安裝 Certbot
sudo apt install certbot python3-certbot-nginx

# 獲取證書
sudo certbot --nginx -d your-domain.com

# 自動續期
sudo crontab -e
# 添加: 0 12 * * * /usr/bin/certbot renew --quiet
```

### 2. 防火牆設定

```bash
# 只允許必要端口
sudo ufw allow 22    # SSH
sudo ufw allow 80    # HTTP
sudo ufw allow 443   # HTTPS
sudo ufw enable
```

### 3. API 安全

添加 API 金鑰驗證：

```python
# 在 app.py 中添加
API_KEY = os.getenv('API_KEY', 'your-secret-key')

@app.before_request
def verify_api_key():
    if request.path.startswith('/api/'):
        api_key = request.headers.get('X-API-Key')
        if api_key != API_KEY:
            return jsonify({'error': 'Invalid API key'}), 401
```

## 📈 監控和日誌

### 1. 應用程式日誌

```python
# 在 app.py 中添加日誌
import logging
from logging.handlers import RotatingFileHandler

if not app.debug:
    file_handler = RotatingFileHandler('logs/lawier-ai.log', maxBytes=10240, backupCount=10)
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    ))
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)
```

### 2. 系統監控

使用 `htop` 或 `systemctl status` 監控服務狀態：

```bash
# 檢查服務狀態
systemctl status lawier-ai-waitlist

# 查看日誌
journalctl -u lawier-ai-waitlist -f
```

## 🔄 更新和維護

### 1. 代碼更新

```bash
# 拉取最新代碼
git pull origin main

# 重啟服務
sudo systemctl restart lawier-ai-waitlist
```

### 2. 資料庫維護

```bash
# 清理舊資料（可選）
sqlite3 backend/waitlist.db "DELETE FROM waitlist_users WHERE join_date < datetime('now', '-1 year');"

# 優化資料庫
sqlite3 backend/waitlist.db "VACUUM;"
```

## 🆘 故障排除

### 常見問題

1. **端口被佔用**:
```bash
lsof -i :5000
sudo kill -9 <PID>
```

2. **權限問題**:
```bash
sudo chown -R www-data:www-data /path/to/app
sudo chmod -R 755 /path/to/app
```

3. **資料庫鎖定**:
```bash
# 檢查資料庫檔案權限
ls -la backend/waitlist.db
chmod 664 backend/waitlist.db
```

### 日誌檢查

```bash
# 查看應用程式日誌
tail -f logs/lawier-ai.log

# 查看 Nginx 日誌
tail -f /var/log/nginx/error.log
tail -f /var/log/nginx/access.log
```

## 📞 支援

如果遇到問題，請檢查：

1. ✅ Python 版本 (3.7+)
2. ✅ 依賴套件安裝
3. ✅ 資料庫檔案權限
4. ✅ 網路連線狀態
5. ✅ 防火牆設定
6. ✅ 服務狀態

更多技術支援，請參考 `backend/README.md` 或聯繫開發團隊。
