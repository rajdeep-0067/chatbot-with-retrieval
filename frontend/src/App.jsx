import React, { useState, useEffect } from "react";
import DocumentUpload from "./components/DocumentUpload";
import ChatInterface from "./components/ChatInterface";
import { api } from "./services/api";

export default function App() {
  const [theme, setTheme] = useState(() => {
    return localStorage.getItem("theme") || "dark";
  });
  const [documents, setDocuments] = useState([]);
  const [messages, setMessages] = useState([]);
  const [generating, setGenerating] = useState(false);

  // Sync theme with DOM and localStorage
  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("theme", theme);
  }, [theme]);

  // Fetch documents list on mount
  useEffect(() => {
    fetchDocuments();
  }, []);

  const fetchDocuments = async () => {
    try {
      const data = await api.listDocuments();
      setDocuments(data);
    } catch (err) {
      console.error("Failed to fetch documents:", err);
    }
  };

  const toggleTheme = () => {
    setTheme(theme === "light" ? "dark" : "light");
  };

  const handleUploadSuccess = async (files) => {
    await api.uploadFiles(files);
    await fetchDocuments();
  };

  const handleDeleteSuccess = async (filename) => {
    await api.deleteDocument(filename);
    await fetchDocuments();
  };

  const handleProcessSuccess = async () => {
    await api.processDocuments();
    await fetchDocuments();
  };

  const handleSendMessage = async (query) => {
    if (generating) return;

    // 1. Add user message
    const userMsg = { role: "user", content: query };
    const currentHistory = [...messages, userMsg];
    setMessages(currentHistory);
    setGenerating(true);

    // 2. Add placeholder AI message
    const aiMsgPlaceholder = { 
      role: "assistant", 
      content: "", 
      sources: [], 
      confidence: 0 
    };
    setMessages([...currentHistory, aiMsgPlaceholder]);

    // 3. Connect to stream
    let contentAccumulator = "";
    
    await api.chatStream(
      query,
      messages, // sends history without the new question
      // onMeta
      (meta) => {
        setMessages((prev) => {
          const updated = [...prev];
          const lastMsg = updated[updated.length - 1];
          if (lastMsg && lastMsg.role === "assistant") {
            lastMsg.sources = meta.sources;
            lastMsg.confidence = meta.confidence;
          }
          return updated;
        });
      },
      // onContent
      (token) => {
        contentAccumulator += token;
        setMessages((prev) => {
          const updated = [...prev];
          const lastMsg = updated[updated.length - 1];
          if (lastMsg && lastMsg.role === "assistant") {
            lastMsg.content = contentAccumulator;
          }
          return updated;
        });
      },
      // onError
      (error) => {
        setMessages((prev) => {
          const updated = [...prev];
          const lastMsg = updated[updated.length - 1];
          if (lastMsg && lastMsg.role === "assistant") {
            lastMsg.content = (lastMsg.content ? lastMsg.content + "\n\n" : "") + `Error: ${error}`;
          }
          return updated;
        });
        setGenerating(false);
      },
      // onDone
      () => {
        setGenerating(false);
      }
    );
  };

  // SVG Theme Icons
  const SunIcon = () => (
    <svg width="20" height="20" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364-6.364l-.707.707M6.343 17.657l-.707.707m12.728 0l-.707-.707M6.343 6.343l-.707-.707m12.728 12.728A9 9 0 115.636 5.636m12.728 12.728L12 12" />
    </svg>
  );

  const MoonIcon = () => (
    <svg width="20" height="20" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
      <path strokeLinecap="round" strokeLinejoin="round" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" />
    </svg>
  );

  return (
    <div className="app-container">
      {/* Sidebar */}
      <div className="sidebar">
        <div className="sidebar-header">
          <span className="sidebar-title">Antigravity RAG</span>
          <button 
            className="theme-toggle-btn" 
            onClick={toggleTheme}
            title={theme === "light" ? "Switch to Dark Mode" : "Switch to Light Mode"}
          >
            {theme === "light" ? <MoonIcon /> : <SunIcon />}
          </button>
        </div>
        
        <DocumentUpload 
          documents={documents}
          onUploadSuccess={handleUploadSuccess}
          onDeleteSuccess={handleDeleteSuccess}
          onProcessSuccess={handleProcessSuccess}
        />
      </div>

      {/* Main chat display */}
      <ChatInterface 
        messages={messages}
        onSendMessage={handleSendMessage}
        generating={generating}
        hasDocuments={documents.some(doc => doc.indexed)}
      />
    </div>
  );
}
