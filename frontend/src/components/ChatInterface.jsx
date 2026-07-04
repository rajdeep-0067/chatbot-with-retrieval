import React, { useState, useEffect, useRef } from "react";

export default function ChatInterface({ 
  messages, 
  onSendMessage, 
  generating, 
  hasDocuments 
}) {
  const [input, setInput] = useState("");
  const [selectedSnippet, setSelectedSnippet] = useState(null); // { source, page, snippet, score }
  const messagesEndRef = useRef(null);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, generating]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || generating) return;
    onSendMessage(input.trim());
    setInput("");
  };

  const handleKeyDown = (e) => {
    // Send message on Enter without Shift
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  // Helper to parse simple markdown and highlight citations
  const renderMessageContent = (text) => {
    if (!text) return null;

    // Separate text by paragraphs
    const paragraphs = text.split("\n\n");

    return paragraphs.map((para, pIdx) => {
      // Look for inline citations like [filename.pdf] or [filename.pdf, page X]
      // Regex matches brackets containing alphanumeric, dot, hyphens, and commas
      const citationRegex = /(\[[a-zA-Z0-9_\-\.]+(?:\s*,\s*page\s*\d+)?\])/g;
      const parts = para.split(citationRegex);

      return (
        <p key={pIdx} style={{ marginBottom: "12px", lineHeight: "1.6" }}>
          {parts.map((part, partIdx) => {
            if (citationRegex.test(part)) {
              // Highlight citation
              return (
                <span 
                  key={partIdx} 
                  style={{
                    backgroundColor: "var(--primary-light)",
                    color: "var(--primary)",
                    fontWeight: "600",
                    fontSize: "0.8rem",
                    padding: "2px 6px",
                    borderRadius: "4px",
                    cursor: "pointer",
                    margin: "0 2px"
                  }}
                  title="Click to view sources below"
                >
                  {part}
                </span>
              );
            }
            // Parse bold **text**
            const boldRegex = /(\*\*[^*]+\*\*)/g;
            const subparts = part.split(boldRegex);
            return subparts.map((subpart, subpartIdx) => {
              if (boldRegex.test(subpart)) {
                return <strong key={subpartIdx}>{subpart.slice(2, -2)}</strong>;
              }
              return subpart;
            });
          })}
        </p>
      );
    });
  };

  // Format confidence score as percentage
  const formatConfidence = (score) => {
    return Math.round(score * 100);
  };

  // Chat input Send icon SVG
  const SendIcon = () => (
    <svg className="send-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
      <path strokeLinecap="round" strokeLinejoin="round" d="M14 5l7 7m0 0l-7 7m7-7H3" />
    </svg>
  );

  return (
    <div className="chat-container">
      {/* Header */}
      <div className="chat-header">
        <div className="chat-model-info">
          <span className="chat-model-title">Document Q&A Chatbot</span>
          <span className="chat-model-status">
            <span className="status-dot"></span>
            RAG Retrieval Active
          </span>
        </div>
      </div>

      {/* Messages Feed */}
      <div className="chat-messages">
        {messages.length === 0 ? (
          <div className="empty-chat">
            <svg className="empty-chat-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.5">
              <path strokeLinecap="round" strokeLinejoin="round" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
            </svg>
            <span className="empty-chat-title">Ask Your Documents Anything</span>
            <p className="empty-chat-desc">
              {!hasDocuments 
                ? "First, upload PDF, DOCX, TXT, CSV, or Markdown files in the sidebar and index them to start chatting." 
                : "Ask a question and the bot will answer using the factual context from your indexed documents."
              }
            </p>
          </div>
        ) : (
          messages.map((msg, index) => (
            <div key={index} className={`message ${msg.role}`}>
              <div className="avatar">
                {msg.role === "user" ? "U" : "AI"}
              </div>
              <div className="message-content">
                <div className="message-bubble">
                  {renderMessageContent(msg.content)}
                </div>

                {/* Sources & Citations (AI Messages only) */}
                {msg.role === "assistant" && msg.sources && msg.sources.length > 0 && (
                  <div className="sources-container">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <span className="sources-title">Sources</span>
                      {msg.confidence !== undefined && (
                        <div className="confidence-indicator">
                          <span>Match Confidence: {formatConfidence(msg.confidence)}%</span>
                          <div className="confidence-bar">
                            <div 
                              className="confidence-fill" 
                              style={{ width: `${formatConfidence(msg.confidence)}%` }}
                            ></div>
                          </div>
                        </div>
                      )}
                    </div>
                    <div className="sources-list">
                      {msg.sources.map((src, sIdx) => (
                        <button 
                          key={sIdx} 
                          className="source-chip"
                          onClick={() => setSelectedSnippet(src)}
                        >
                          <svg width="12" height="12" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                            <path strokeLinecap="round" strokeLinejoin="round" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
                          </svg>
                          <span>
                            {src.source}
                            {src.page ? `, page ${src.page}` : ""}
                          </span>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))
        )}

        {/* Typing indicator */}
        {generating && (
          <div className="message assistant">
            <div className="avatar">AI</div>
            <div className="message-content">
              <div className="message-bubble">
                <div className="typing-indicator">
                  <div className="typing-dot"></div>
                  <div className="typing-dot"></div>
                  <div className="typing-dot"></div>
                </div>
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input panel */}
      <div className="input-container">
        <form onSubmit={handleSubmit} className="input-box-wrapper">
          <textarea
            className="chat-input"
            placeholder={
              !hasDocuments 
                ? "Please upload and process documents first..." 
                : "Ask something about your documents (Shift+Enter for new line)..."
            }
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={!hasDocuments || generating}
            rows={1}
          />
          <button 
            type="submit" 
            className="send-btn"
            disabled={!input.trim() || !hasDocuments || generating}
          >
            <SendIcon />
          </button>
        </form>
        <div className="input-disclaimer">
          Chatbot queries rely on local document content retrieval context.
        </div>
      </div>

      {/* Snippet Preview Modal */}
      {selectedSnippet && (
        <div className="snippet-modal-overlay" onClick={() => setSelectedSnippet(null)}>
          <div className="snippet-modal" onClick={(e) => e.stopPropagation()}>
            <div className="snippet-modal-header">
              <span className="snippet-modal-title">
                Source: {selectedSnippet.source} 
                {selectedSnippet.page ? ` (page ${selectedSnippet.page})` : ""}
              </span>
              <button 
                style={{ background: "transparent", border: "none", fontSize: "1.25rem", cursor: "pointer", color: "var(--text-secondary)" }}
                onClick={() => setSelectedSnippet(null)}
              >
                &times;
              </button>
            </div>
            <div style={{ fontSize: "0.75rem", color: "var(--text-muted)", display: "flex", gap: "10px" }}>
              <span>Similarity Match: {Math.round(selectedSnippet.score * 100)}%</span>
            </div>
            <div className="snippet-modal-body">
              "{selectedSnippet.snippet}"
            </div>
            <button 
              className="snippet-modal-close"
              onClick={() => setSelectedSnippet(null)}
            >
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
