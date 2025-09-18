import { useState, useEffect } from 'react';
import './App.css';

interface Document {
  doc_id: string;
  title: string;
  filename: string;
  file_type: string;
  file_size: number;
  summary: string;
  processing_status: string;
  created_at: string;
  user_email: string;
  faqs?: FAQ[];
}

interface FAQ {
  question: string;
  answer: string;
  created_at?: string;
}

interface SearchResult {
  doc_id: string;
  title: string;
  chunk_content: string;
  summary: string;
  score: number;
  position: number;
}

interface Stats {
  total_documents: number;
  today_uploads: number;
  today_searches: number;
  status_distribution: Record<string, number>;
  type_distribution: Record<string, number>;
}

function App() {
  const [activeTab, setActiveTab] = useState<'upload' | 'documents' | 'search' | 'stats'>('upload');
  const [documents, setDocuments] = useState<Document[]>([]);
  const [selectedDocument, setSelectedDocument] = useState<Document | null>(null);
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);

  const API_BASE_URL = 'http://localhost:5000/api';

  useEffect(() => {
    fetchDocuments();
    fetchStats();
  }, []);

  const fetchDocuments = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/documents`);
      const result = await response.json();
      if (result.success) {
        setDocuments(result.data.documents);
      }
    } catch (error) {
      console.error('獲取文檔列表失敗:', error);
    }
  };

  const fetchStats = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/documents/stats`);
      const result = await response.json();
      if (result.success) {
        setStats(result.data);
      }
    } catch (error) {
      console.error('獲取統計信息失敗:', error);
    }
  };

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);
    formData.append('user_email', 'student@example.com'); // 可以從用戶輸入獲取

    try {
      const response = await fetch(`${API_BASE_URL}/documents/upload`, {
        method: 'POST',
        body: formData
      });
      
      const result = await response.json();
      if (result.success) {
        alert('文件上傳成功！AI正在處理您的文檔...');
        fetchDocuments();
        fetchStats();
        // 重置文件輸入
        event.target.value = '';
      } else {
        alert(`上傳失敗：${result.error}`);
      }
    } catch (error) {
      console.error('上傳失敗:', error);
      alert('上傳失敗，請檢查網絡連接');
    } finally {
      setUploading(false);
    }
  };

  const handleDocumentClick = async (docId: string) => {
    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/documents/${docId}`);
      const result = await response.json();
      if (result.success) {
        setSelectedDocument(result.data);
      }
    } catch (error) {
      console.error('獲取文檔詳情失敗:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;

    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/knowledge/search`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query: searchQuery,
          top_k: 10
        })
      });
      
      const result = await response.json();
      if (result.success) {
        setSearchResults(result.data.results);
      } else {
        alert(`搜索失敗：${result.error}`);
      }
    } catch (error) {
      console.error('搜索失敗:', error);
      alert('搜索失敗，請檢查網絡連接');
    } finally {
      setLoading(false);
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return '#4CAF50';
      case 'processing': return '#FF9800';
      case 'failed': return '#F44336';
      default: return '#9E9E9E';
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'completed': return '已完成';
      case 'processing': return '處理中';
      case 'failed': return '處理失敗';
      case 'pending': return '等待處理';
      default: return '未知狀態';
    }
  };

  return (
    <div className="app">
      <header className="header">
        <h1>📚 AI文件摘要與知識庫助手</h1>
        <p>幫助學生快速處理文件、生成摘要和FAQ</p>
      </header>

      <nav className="nav-tabs">
        <button 
          className={activeTab === 'upload' ? 'active' : ''}
          onClick={() => setActiveTab('upload')}
        >
          📤 上傳文件
        </button>
        <button 
          className={activeTab === 'documents' ? 'active' : ''}
          onClick={() => setActiveTab('documents')}
        >
          📄 文件管理
        </button>
        <button 
          className={activeTab === 'search' ? 'active' : ''}
          onClick={() => setActiveTab('search')}
        >
          🔍 知識庫搜索
        </button>
        <button 
          className={activeTab === 'stats' ? 'active' : ''}
          onClick={() => setActiveTab('stats')}
        >
          📊 統計資訊
        </button>
      </nav>

      <main className="main-content">
        {activeTab === 'upload' && (
          <div className="upload-section">
            <div className="upload-card">
              <h2>上傳文件</h2>
              <p>支援格式：PDF、Word文檔 (.docx/.doc)、文本文件 (.txt)</p>
              <div className="upload-area">
                <input
                  type="file"
                  id="fileInput"
                  accept=".pdf,.docx,.doc,.txt"
                  onChange={handleFileUpload}
                  disabled={uploading}
                  style={{ display: 'none' }}
                />
                <label htmlFor="fileInput" className="upload-button">
                  {uploading ? '⏳ 上傳中...' : '📁 選擇文件'}
                </label>
                <p className="upload-hint">
                  點擊選擇文件，AI將自動生成摘要和FAQ
                </p>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'documents' && (
          <div className="documents-section">
            <div className="documents-list">
              <h2>文件列表 ({documents.length})</h2>
              {documents.length === 0 ? (
                <p className="empty-state">尚無文件，請先上傳文檔</p>
              ) : (
                <div className="documents-grid">
                  {documents.map((doc) => (
                    <div
                      key={doc.doc_id}
                      className="document-card"
                      onClick={() => handleDocumentClick(doc.doc_id)}
                    >
                      <div className="doc-header">
                        <h3>{doc.title}</h3>
                        <span 
                          className="status-badge"
                          style={{ backgroundColor: getStatusColor(doc.processing_status) }}
                        >
                          {getStatusText(doc.processing_status)}
                        </span>
                      </div>
                      <div className="doc-info">
                        <p>📄 {doc.filename}</p>
                        <p>📏 {formatFileSize(doc.file_size)}</p>
                        <p>⏰ {new Date(doc.created_at).toLocaleString('zh-TW')}</p>
                      </div>
                      {doc.summary && (
                        <p className="doc-summary">{doc.summary.substring(0, 150)}...</p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {selectedDocument && (
              <div className="document-detail">
                <div className="detail-header">
                  <h2>{selectedDocument.title}</h2>
                  <button onClick={() => setSelectedDocument(null)}>✕</button>
                </div>
                
                <div className="detail-content">
                  <div className="summary-section">
                    <h3>📝 文件摘要</h3>
                    <p>{selectedDocument.summary || '暫無摘要'}</p>
                  </div>

                  {selectedDocument.faqs && selectedDocument.faqs.length > 0 && (
                    <div className="faq-section">
                      <h3>❓ 常見問題 (FAQ)</h3>
                      {selectedDocument.faqs.map((faq, index) => (
                        <div key={index} className="faq-item">
                          <details>
                            <summary>{faq.question}</summary>
                            <p>{faq.answer}</p>
                          </details>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'search' && (
          <div className="search-section">
            <div className="search-card">
              <h2>知識庫搜索</h2>
              <div className="search-input">
                <input
                  type="text"
                  placeholder="輸入您想搜索的內容..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
                />
                <button onClick={handleSearch} disabled={loading}>
                  {loading ? '⏳' : '🔍'} 搜索
                </button>
              </div>
            </div>

            {searchResults.length > 0 && (
              <div className="search-results">
                <h3>搜索結果 ({searchResults.length})</h3>
                {searchResults.map((result, index) => (
                  <div key={index} className="search-result-item">
                    <h4>{result.title}</h4>
                    <p className="result-snippet">{result.chunk_content}</p>
                    <div className="result-meta">
                      <span>相似度: {(result.score * 100).toFixed(1)}%</span>
                      <span>文檔ID: {result.doc_id}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === 'stats' && (
          <div className="stats-section">
            <h2>統計資訊</h2>
            {stats ? (
              <div className="stats-grid">
                <div className="stat-card">
                  <h3>📚 總文檔數</h3>
                  <p className="stat-number">{stats.total_documents}</p>
                </div>
                <div className="stat-card">
                  <h3>📤 今日上傳</h3>
                  <p className="stat-number">{stats.today_uploads}</p>
                </div>
                <div className="stat-card">
                  <h3>🔍 今日搜索</h3>
                  <p className="stat-number">{stats.today_searches}</p>
                </div>
                
                <div className="stat-card">
                  <h3>📊 文件類型分佈</h3>
                  {Object.entries(stats.type_distribution).map(([type, count]) => (
                    <div key={type} className="stat-item">
                      <span>{type.toUpperCase()}</span>
                      <span>{count}</span>
                    </div>
                  ))}
                </div>
                
                <div className="stat-card">
                  <h3>⚡ 處理狀態</h3>
                  {Object.entries(stats.status_distribution).map(([status, count]) => (
                    <div key={status} className="stat-item">
                      <span>{getStatusText(status)}</span>
                      <span>{count}</span>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <p>加載統計信息中...</p>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
