import openai
import PyPDF2
import docx
import io
import re
from typing import List, Dict, Any, Optional
import json
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
import hashlib
from datetime import datetime
import os

class DocumentProcessor:
    """文件處理和AI摘要生成器"""
    
    def __init__(self, openai_api_key: Optional[str] = None):
        # 設置OpenAI API Key
        if openai_api_key:
            openai.api_key = openai_api_key
        else:
            openai.api_key = os.getenv('OPENAI_API_KEY')
        
        # 初始化句子轉換器用於知識庫向量檢索
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        self.vector_dim = 384  # all-MiniLM-L6-v2 的向量維度
        
    def extract_text_from_file(self, file_content: bytes, filename: str) -> str:
        """從不同格式的文件中提取文字"""
        file_ext = filename.lower().split('.')[-1]
        
        try:
            if file_ext == 'pdf':
                return self._extract_from_pdf(file_content)
            elif file_ext in ['docx', 'doc']:
                return self._extract_from_docx(file_content)
            elif file_ext == 'txt':
                return file_content.decode('utf-8')
            else:
                raise ValueError(f"不支援的文件格式: {file_ext}")
        except Exception as e:
            raise Exception(f"文件處理失敗: {str(e)}")
    
    def _extract_from_pdf(self, file_content: bytes) -> str:
        """從PDF文件提取文字"""
        pdf_file = io.BytesIO(file_content)
        pdf_reader = PyPDF2.PdfReader(pdf_file)
        text = ""
        
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        
        return text.strip()
    
    def _extract_from_docx(self, file_content: bytes) -> str:
        """從DOCX文件提取文字"""
        docx_file = io.BytesIO(file_content)
        doc = docx.Document(docx_file)
        text = ""
        
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        
        return text.strip()
    
    def generate_summary(self, text: str, max_length: int = 500) -> Dict[str, str]:
        """使用OpenAI生成文件摘要"""
        try:
            # 清理文本
            cleaned_text = self._clean_text(text)
            
            # 如果文本太短，直接返回
            if len(cleaned_text) < 100:
                return {
                    'summary': cleaned_text,
                    'key_points': [cleaned_text],
                    'length': len(cleaned_text)
                }
            
            # 調用OpenAI API生成摘要
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "你是一個專業的文件摘要助手。請為學生提供簡潔明瞭的摘要，並提取重要要點。"},
                    {"role": "user", "content": f"請為以下文件生成摘要，摘要長度控制在{max_length}字以內，並提取3-5個重要要點：\n\n{cleaned_text}"}
                ],
                max_tokens=800,
                temperature=0.3
            )
            
            summary_text = response.choices[0].message.content.strip()
            
            # 嘗試分離摘要和要點
            parts = summary_text.split('\n')
            summary = ""
            key_points = []
            
            for part in parts:
                if part.strip().startswith(('•', '-', '*', '1.', '2.', '3.', '4.', '5.')):
                    key_points.append(part.strip())
                elif part.strip() and not key_points:
                    summary += part.strip() + " "
            
            if not summary and parts:
                summary = parts[0].strip()
            
            return {
                'summary': summary.strip(),
                'key_points': key_points,
                'length': len(summary)
            }
            
        except Exception as e:
            raise Exception(f"摘要生成失敗: {str(e)}")
    
    def generate_faq(self, text: str, num_questions: int = 5) -> List[Dict[str, str]]:
        """基於文件內容生成FAQ"""
        try:
            cleaned_text = self._clean_text(text)
            
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "你是一個專業的教學助手。基於文件內容，為學生生成可能會問的問題和答案。"},
                    {"role": "user", "content": f"基於以下文件內容，生成{num_questions}個學生可能會問的問題和對應的答案。請以JSON格式返回，格式為：[{{\"question\": \"問題\", \"answer\": \"答案\"}}]：\n\n{cleaned_text[:2000]}"}
                ],
                max_tokens=1000,
                temperature=0.4
            )
            
            faq_text = response.choices[0].message.content.strip()
            
            # 嘗試解析JSON
            try:
                faq_data = json.loads(faq_text)
                if isinstance(faq_data, list):
                    return faq_data[:num_questions]
            except json.JSONDecodeError:
                pass
            
            # 如果JSON解析失敗，嘗試手動解析
            faq_list = []
            lines = faq_text.split('\n')
            current_q = ""
            current_a = ""
            
            for line in lines:
                line = line.strip()
                if line.startswith(('Q:', 'question:', '問:', '問題:')):
                    if current_q and current_a:
                        faq_list.append({"question": current_q, "answer": current_a})
                    current_q = line.replace('Q:', '').replace('question:', '').replace('問:', '').replace('問題:', '').strip()
                    current_a = ""
                elif line.startswith(('A:', 'answer:', '答:', '答案:')):
                    current_a = line.replace('A:', '').replace('answer:', '').replace('答:', '').replace('答案:', '').strip()
                elif current_a:
                    current_a += " " + line
            
            if current_q and current_a:
                faq_list.append({"question": current_q, "answer": current_a})
            
            return faq_list[:num_questions] if faq_list else [{"question": "無法生成FAQ", "answer": "文件內容不足以生成有效的FAQ"}]
            
        except Exception as e:
            raise Exception(f"FAQ生成失敗: {str(e)}")
    
    def _clean_text(self, text: str) -> str:
        """清理文本內容"""
        # 移除多餘的空白和換行
        text = re.sub(r'\s+', ' ', text)
        # 移除特殊字符
        text = re.sub(r'[^\w\s\u4e00-\u9fff.,!?;:()\-]', '', text)
        return text.strip()

class KnowledgeBase:
    """知識庫管理系統"""
    
    def __init__(self, db_path: str = "knowledge_base"):
        self.db_path = db_path
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        self.vector_dim = 384
        
        # 創建必要的目錄
        os.makedirs(db_path, exist_ok=True)
        
        # 初始化或加載向量索引
        self.index_path = os.path.join(db_path, "vector_index.faiss")
        self.metadata_path = os.path.join(db_path, "metadata.json")
        
        self._load_or_create_index()
    
    def _load_or_create_index(self):
        """加載或創建向量索引"""
        if os.path.exists(self.index_path) and os.path.exists(self.metadata_path):
            self.index = faiss.read_index(self.index_path)
            with open(self.metadata_path, 'r', encoding='utf-8') as f:
                self.metadata = json.load(f)
        else:
            self.index = faiss.IndexFlatIP(self.vector_dim)  # 使用內積相似度
            self.metadata = {"documents": [], "chunks": []}
    
    def add_document(self, doc_id: str, title: str, content: str, 
                    summary: str, faq: List[Dict[str, str]]) -> int:
        """添加文檔到知識庫"""
        # 將文檔分割成塊
        chunks = self._split_into_chunks(content)
        
        # 生成向量
        chunk_embeddings = self.embedder.encode(chunks)
        
        # 添加到向量索引
        self.index.add(chunk_embeddings.astype('float32'))
        
        # 保存元數據
        doc_metadata = {
            "doc_id": doc_id,
            "title": title,
            "content": content,
            "summary": summary,
            "faq": faq,
            "created_at": datetime.now().isoformat(),
            "chunk_count": len(chunks)
        }
        
        self.metadata["documents"].append(doc_metadata)
        
        # 保存塊元數據
        start_idx = len(self.metadata["chunks"])
        for i, chunk in enumerate(chunks):
            chunk_metadata = {
                "chunk_id": start_idx + i,
                "doc_id": doc_id,
                "content": chunk,
                "position": i
            }
            self.metadata["chunks"].append(chunk_metadata)
        
        # 保存到磁盤
        self._save_index()
        
        return len(chunks)
    
    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """搜索相關文檔"""
        if self.index.ntotal == 0:
            return []
        
        # 生成查詢向量
        query_embedding = self.embedder.encode([query]).astype('float32')
        
        # 搜索相似向量
        scores, indices = self.index.search(query_embedding, min(top_k, self.index.ntotal))
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self.metadata["chunks"]):
                chunk = self.metadata["chunks"][idx]
                doc = next((d for d in self.metadata["documents"] if d["doc_id"] == chunk["doc_id"]), None)
                
                if doc:
                    results.append({
                        "doc_id": doc["doc_id"],
                        "title": doc["title"],
                        "chunk_content": chunk["content"],
                        "summary": doc["summary"],
                        "score": float(score),
                        "position": chunk["position"]
                    })
        
        return results
    
    def get_document_faq(self, doc_id: str) -> List[Dict[str, str]]:
        """獲取文檔的FAQ"""
        doc = next((d for d in self.metadata["documents"] if d["doc_id"] == doc_id), None)
        return doc["faq"] if doc else []
    
    def get_all_documents(self) -> List[Dict[str, Any]]:
        """獲取所有文檔列表"""
        return [{
            "doc_id": doc["doc_id"],
            "title": doc["title"],
            "summary": doc["summary"],
            "created_at": doc["created_at"],
            "chunk_count": doc["chunk_count"]
        } for doc in self.metadata["documents"]]
    
    def _split_into_chunks(self, text: str, chunk_size: int = 500) -> List[str]:
        """將文本分割成塊"""
        words = text.split()
        chunks = []
        current_chunk = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) > chunk_size and current_chunk:
                chunks.append(' '.join(current_chunk))
                current_chunk = [word]
                current_length = len(word)
            else:
                current_chunk.append(word)
                current_length += len(word) + 1  # +1 for space
        
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        return chunks
    
    def _save_index(self):
        """保存向量索引和元數據"""
        faiss.write_index(self.index, self.index_path)
        with open(self.metadata_path, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, ensure_ascii=False, indent=2)