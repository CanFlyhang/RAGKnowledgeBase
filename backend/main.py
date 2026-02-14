from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import os
from dotenv import load_dotenv

# Import our modules
from rag_engine import rag_engine
import database

# Load environment variables
load_dotenv()

# Initialize Database
database.init_db()

app = FastAPI(title="DeepSeek RAG Knowledge Base")

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    question: str

class ChatResponse(BaseModel):
    answer: str
    sources: List[str]

@app.get("/")
async def root():
    return {"message": "DeepSeek RAG API is running"}

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    result = await rag_engine.process_file(file)
    if result["status"] == "error":
        raise HTTPException(status_code=500, detail=result["message"])
    return result

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    answer, sources = rag_engine.answer_question(request.question)
    
    # Save to history
    database.add_history(request.question, answer, sources)
    
    return {"answer": answer, "sources": sources}

@app.get("/history")
async def get_history():
    return database.get_history()

@app.delete("/knowledge-base")
async def clear_knowledge_base():
    rag_engine.clear_database()
    return {"message": "Knowledge base cleared successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
