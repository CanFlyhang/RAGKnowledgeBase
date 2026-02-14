import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { Send, Upload, Trash2, Database, MessageSquare } from 'lucide-react';

// Types
interface Message {
  role: 'user' | 'assistant';
  content: string;
  sources?: string[];
}

interface FileStatus {
  filename: string;
  status: 'success' | 'error' | 'pending';
}

function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [showKnowledge, setShowKnowledge] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<FileStatus | null>(null);
  
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim()) return;
    
    const userMessage = { role: 'user' as const, content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    try {
      const response = await axios.post('/api/chat', { question: input });
      const aiMessage = { 
        role: 'assistant' as const, 
        content: response.data.answer,
        sources: response.data.sources
      };
      setMessages(prev => [...prev, aiMessage]);
    } catch (error) {
      console.error(error);
      setMessages(prev => [...prev, { role: 'assistant', content: "Error: Failed to get response. Please ensure backend is running." }]);
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || e.target.files.length === 0) return;
    
    const file = e.target.files[0];
    const formData = new FormData();
    formData.append('file', file);
    
    setUploadStatus({ filename: file.name, status: 'pending' });
    
    try {
      await axios.post('/api/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setUploadStatus({ filename: file.name, status: 'success' });
      alert("File uploaded and indexed successfully!");
    } catch (error) {
      console.error(error);
      setUploadStatus({ filename: file.name, status: 'error' });
      alert("Upload failed.");
    }
  };

  const handleClearKnowledge = async () => {
    if (confirm("Are you sure you want to clear the entire knowledge base? This cannot be undone.")) {
      try {
        await axios.delete('/api/knowledge-base');
        alert("Knowledge base cleared.");
        setUploadStatus(null);
      } catch (error) {
        alert("Failed to clear knowledge base.");
      }
    }
  };

  return (
    <div className="flex h-screen bg-gray-100">
      {/* Sidebar / Knowledge Panel */}
      <div className={`fixed inset-y-0 left-0 w-64 bg-white shadow-lg transform ${showKnowledge ? 'translate-x-0' : '-translate-x-full'} transition-transform duration-300 ease-in-out z-20 md:relative md:translate-x-0`}>
        <div className="p-4 border-b">
          <h2 className="text-xl font-bold flex items-center gap-2">
            <Database className="w-5 h-5" /> Knowledge Base
          </h2>
        </div>
        
        <div className="p-4 space-y-4">
          <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center hover:border-blue-500 transition-colors">
            <input 
              type="file" 
              id="file-upload" 
              className="hidden" 
              onChange={handleFileUpload}
              accept=".pdf,.txt,.md,.docx"
            />
            <label htmlFor="file-upload" className="cursor-pointer flex flex-col items-center gap-2">
              <Upload className="w-8 h-8 text-gray-400" />
              <span className="text-sm text-gray-500">Upload Document</span>
            </label>
          </div>
          
          {uploadStatus && (
            <div className={`text-sm p-2 rounded ${uploadStatus.status === 'success' ? 'bg-green-100 text-green-700' : uploadStatus.status === 'error' ? 'bg-red-100 text-red-700' : 'bg-blue-100 text-blue-700'}`}>
              {uploadStatus.filename}: {uploadStatus.status}
            </div>
          )}

          <div className="mt-8 pt-8 border-t">
            <button 
              onClick={handleClearKnowledge}
              className="w-full flex items-center justify-center gap-2 px-4 py-2 bg-red-50 text-red-600 rounded hover:bg-red-100 transition-colors"
            >
              <Trash2 className="w-4 h-4" /> Clear Knowledge Base
            </button>
          </div>
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col h-full relative">
        <header className="bg-white shadow p-4 flex items-center justify-between md:hidden z-10">
          <button onClick={() => setShowKnowledge(!showKnowledge)} className="p-2">
            <Database className="w-6 h-6" />
          </button>
          <span className="font-bold">DeepSeek RAG</span>
        </header>

        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 && (
            <div className="text-center text-gray-500 mt-20">
              <MessageSquare className="w-16 h-16 mx-auto mb-4 opacity-20" />
              <p className="text-lg">Start asking questions based on your knowledge base.</p>
              <p className="text-sm mt-2 text-gray-400">Powered by DeepSeek & LangChain</p>
            </div>
          )}
          
          {messages.map((msg, idx) => (
            <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[80%] rounded-lg p-4 ${msg.role === 'user' ? 'bg-blue-600 text-white' : 'bg-white shadow text-gray-800'}`}>
                <div className="whitespace-pre-wrap">{msg.content}</div>
                {msg.sources && msg.sources.length > 0 && (
                  <div className="mt-2 pt-2 border-t border-gray-100 text-xs text-gray-500">
                    <p className="font-semibold">Sources:</p>
                    <ul className="list-disc list-inside">
                      {msg.sources.map((s, i) => (
                        <li key={i}>{s}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        <div className="p-4 bg-white border-t">
          <div className="max-w-4xl mx-auto flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()}
              placeholder="Ask a question..."
              className="flex-1 p-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              disabled={loading}
            />
            <button 
              onClick={handleSend}
              disabled={loading || !input.trim()}
              className="p-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <Send className="w-5 h-5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

export default App
