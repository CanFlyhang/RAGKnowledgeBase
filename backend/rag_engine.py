import os
import shutil
from typing import List, Dict, Any, Tuple
from fastapi import UploadFile
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, TextLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from dotenv import load_dotenv
try:
    # 轻量嵌入模型，启动更快
    from langchain_community.embeddings import FastEmbedEmbeddings  # 需要安装 fastembed
except Exception:
    FastEmbedEmbeddings = None

# Load environment variables
load_dotenv()

# Constants
CHROMA_PATH = "chroma_db"
UPLOAD_DIR = "uploaded_files"

# Ensure directories exist
os.makedirs(CHROMA_PATH, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

class RAGEngine:
    def __init__(self):
        # 延迟初始化，避免后端启动时阻塞或下载模型
        self.embedding_function = None
        self.vector_store = None
        
        # Initialize LLM (DeepSeek)
        api_key = os.getenv("DEEPSEEK_API_KEY")
        base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        
        if api_key and api_key.startswith("sk-"):
            self.llm = ChatOpenAI(
                model="deepseek-chat", 
                api_key=api_key,
                base_url=base_url,
                temperature=0.3
            )
        else:
            print("Warning: DEEPSEEK_API_KEY not found or invalid. LLM features will be disabled.")
            self.llm = None
    
    def _ensure_initialized(self):
        """
        确保嵌入模型与向量库已初始化（惰性加载，首次使用时才创建）
        """
        if self.embedding_function is None:
            provider = os.getenv("EMBEDDING_PROVIDER", "fast").lower()
            if provider == "fast" and FastEmbedEmbeddings is not None:
                # 使用 FastEmbed，安装体积小、启动迅速
                self.embedding_function = FastEmbedEmbeddings()
            else:
                # 回退到 HuggingFace 本地嵌入模型（首次会下载，较慢）
                self.embedding_function = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        if self.vector_store is None:
            self.vector_store = Chroma(
                persist_directory=CHROMA_PATH,
                embedding_function=self.embedding_function
            )

    async def process_file(self, file: UploadFile) -> Dict[str, Any]:
        """
        Save uploaded file, load it, split it, and add to vector store.
        """
        # 惰性初始化，避免后端启动阻塞
        self._ensure_initialized()
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        
        # Save file to disk temporarily
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        try:
            # Load document based on extension
            documents = self._load_document(file_path)
            
            if not documents:
                return {"status": "failed", "message": "No content found in file"}
                
            # Split text into chunks
            # 延迟导入文本切分库，避免启动时大量依赖初始化
            from langchain_text_splitters import RecursiveCharacterTextSplitter
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
                add_start_index=True
            )
            chunks = text_splitter.split_documents(documents)
            
            # Add to Vector Store
            self.vector_store.add_documents(chunks)
            
            return {
                "status": "success", 
                "filename": file.filename, 
                "chunks_count": len(chunks)
            }
            
        except Exception as e:
            return {"status": "error", "message": str(e)}
        finally:
            # Optional: Clean up uploaded file if you don't want to keep originals
            # os.remove(file_path)
            pass

    def _load_document(self, file_path: str) -> List[Document]:
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".pdf":
            loader = PyPDFLoader(file_path)
        elif ext == ".docx":
            loader = Docx2txtLoader(file_path)
        elif ext in [".txt", ".md"]:
            loader = TextLoader(file_path, encoding="utf-8")
        else:
            raise ValueError(f"Unsupported file type: {ext}")
            
        return loader.load()

    def search(self, query: str, k: int = 3) -> List[Document]:
        """
        Search for relevant documents in the vector store.
        """
        self._ensure_initialized()
        return self.vector_store.similarity_search(query, k=k)

    def answer_question(self, question: str) -> Tuple[str, List[str]]:
        """
        Generate answer using RAG.
        Returns (answer, list_of_sources)
        """
        if not self.llm:
            return "Error: DeepSeek API Key is missing. Please configure backend/.env file.", []

        # 1. Retrieve relevant documents
        self._ensure_initialized()
        docs = self.search(question, k=3)
        
        # 2. Prepare Context
        context_text = "\n\n".join([doc.page_content for doc in docs])
        sources = list(set([doc.metadata.get("source", "Unknown") for doc in docs]))
        
        # 3. Construct Prompt
        if not context_text:
            # Fallback to general knowledge if no context found (or prompt to use general knowledge)
            # But for RAG, usually we still want to provide context even if empty, or handle it explicitly.
            # Here we follow the logic: If empty, use LLM's own knowledge but mention it.
            system_prompt = "You are a helpful assistant."
            user_prompt = f"Question: {question}"
        else:
            system_prompt = """You are a helpful assistant for a Knowledge Base Q&A system.
Use the following pieces of retrieved context to answer the question. 
If the answer is not in the context, say that you don't know based on the knowledge base, but then try to answer using your general knowledge, explicitly stating that it is from general knowledge.
Keep the answer concise."""
            user_prompt = f"Context:\n{context_text}\n\nQuestion: {question}"

        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("user", user_prompt)
        ])

        # 4. Generate Answer
        chain = prompt | self.llm | StrOutputParser()
        answer = chain.invoke({})
        
        return answer, sources

    def clear_database(self):
        """
        Clear all data from the vector store.
        """
        self._ensure_initialized()
        self.vector_store.delete_collection()
        # Re-initialize to reset connection
        self.vector_store = Chroma(
            persist_directory=CHROMA_PATH,
            embedding_function=self.embedding_function
        )

# Singleton instance
rag_engine = RAGEngine()
