# AI文件摘要與知識庫助手

這是一個專為學生設計的AI文件摘要與知識庫助手，可以快速處理大量文章、生成摘要、創建FAQ，並提供智能搜索功能。

## ✨ 功能特色

### 📄 文件處理
- **多格式支援**：PDF、Word文檔(.docx/.doc)、文本文件(.txt)
- **智能提取**：自動提取文檔內容並進行預處理
- **批量處理**：支持多個文檔同時處理

### 🤖 AI智能分析
- **自動摘要生成**：使用GPT-3.5-turbo生成精準摘要
- **FAQ自動生成**：基於文檔內容自動生成常見問題和答案
- **關鍵要點提取**：智能提取文檔核心要點

### 🔍 知識庫搜索
- **語意搜索**：使用sentence-transformers進行智能向量搜索
- **相似度排序**：根據內容相關性排序搜索結果
- **快速檢索**：基於FAISS的高效向量檢索系統

### 📊 數據管理
- **文件管理**：完整的文檔生命周期管理
- **統計分析**：文檔處理狀態、類型分布等統計信息
- **搜索日誌**：記錄和分析用戶搜索行為

## 🚀 快速開始

### 前置需求
- Python 3.8+
- Node.js 16+
- OpenAI API Key

### 1. 後端設置

#### 安裝Python依賴
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

#### 配置環境變量
```bash
# 複製環境變量模板
cp .env.example .env

# 編輯.env文件，添加你的OpenAI API Key
# OPENAI_API_KEY=your_openai_api_key_here
```

#### 啟動後端服務
```bash
python app.py
```

後端服務將在 http://localhost:5000 啟動

### 2. 前端設置

#### 安裝Node.js依賴
```bash
cd ..  # 回到項目根目錄
npm install
```

#### 啟動前端開發服務器
```bash
npm run dev
```

前端服務將在 http://localhost:5173 啟動

## 📱 使用指南

### 上傳文件
1. 點擊「上傳文件」標籤
2. 選擇支援的文件格式（PDF、Word、TXT）
3. 等待AI處理完成

### 查看摘要和FAQ
1. 在「文件管理」標籤中查看已處理的文檔
2. 點擊文檔卡片查看詳細信息
3. 查看AI生成的摘要和FAQ

### 搜索知識庫
1. 在「知識庫搜索」標籤中輸入查詢內容
2. 系統會從所有文檔中搜索相關內容
3. 結果按相似度排序顯示

### 查看統計信息
1. 在「統計資訊」標籤中查看系統使用情況
2. 包括文檔數量、處理狀態、搜索次數等

## 🛠 技術架構

### 後端技術棧
- **Flask**：Web框架
- **SQLite**：數據庫
- **OpenAI GPT-3.5-turbo**：AI摘要和FAQ生成
- **sentence-transformers**：文本向量化
- **FAISS**：向量索引和檢索
- **PyPDF2**：PDF文件處理
- **python-docx**：Word文檔處理

### 前端技術棧
- **React 18**：用戶界面框架
- **TypeScript**：類型安全
- **Vite**：構建工具
- **CSS3**：響應式設計

### AI處理流程
```
文檔上傳 → 文本提取 → AI摘要生成 → FAQ生成 → 向量化 → 存儲到知識庫
```

## 📊 API接口

### 文檔管理
- `POST /api/documents/upload` - 上傳並處理文檔
- `GET /api/documents` - 獲取文檔列表
- `GET /api/documents/{doc_id}` - 獲取文檔詳情
- `DELETE /api/documents/{doc_id}` - 刪除文檔

### 知識庫搜索
- `POST /api/knowledge/search` - 搜索知識庫
- `GET /api/knowledge/faq/{doc_id}` - 獲取文檔FAQ

### 統計信息
- `GET /api/documents/stats` - 獲取統計信息

## 🔧 配置選項

### AI模型配置
- 摘要長度：最大500字
- FAQ數量：每文檔5個問答
- 搜索結果：最多10個相關段落

### 文件限制
- 最大文件大小：16MB
- 支援格式：PDF, DOCX, DOC, TXT
- 同時處理：單文件處理模式

## 🚨 注意事項

### OpenAI API使用
- 需要有效的OpenAI API Key
- API調用會產生費用，建議監控使用量
- 建議設置API使用限額

### 數據安全
- 文檔內容存儲在本地數據庫
- 建議定期備份重要數據
- 敏感文檔請謹慎上傳

### 性能優化
- 大文件處理可能需要較長時間
- 向量搜索在文檔數量增加時可能變慢
- 建議定期清理無用文檔

## 🐛 故障排除

### 常見問題

**1. 上傳文件失敗**
- 檢查文件格式是否支援
- 確認文件大小不超過16MB
- 檢查網絡連接

**2. AI處理失敗**
- 確認OpenAI API Key配置正確
- 檢查API額度是否充足
- 查看後端日誌錯誤信息

**3. 搜索無結果**
- 確認已有文檔上傳並處理完成
- 嘗試使用不同的關鍵詞
- 檢查知識庫是否正常建立

## 📈 未來規劃

### 計劃功能
- [ ] 支援更多文件格式（PPT、Excel等）
- [ ] 多語言處理能力
- [ ] 用戶管理和權限控制
- [ ] 文檔協作和分享
- [ ] 移動端適配
- [ ] 批量文檔處理
- [ ] 自定義AI模型選擇

### 性能優化
- [ ] 異步任務處理
- [ ] 分布式向量存儲
- [ ] 緩存機制優化
- [ ] 數據庫查詢優化

## 🤝 貢獻指南

歡迎提交Issue和Pull Request來改善這個項目！

### 開發流程
1. Fork本項目
2. 創建功能分支
3. 提交更改
4. 創建Pull Request

## 📄 許可證

本項目採用MIT許可證，詳見LICENSE文件。

## 📞 聯繫方式

如有問題或建議，請通過以下方式聯繫：
- 創建GitHub Issue
- 發送郵件至項目維護者

---

**祝你使用愉快！ 📚🤖**