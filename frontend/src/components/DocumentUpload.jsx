import React, { useState, useRef } from "react";

export default function DocumentUpload({ 
  documents, 
  onUploadSuccess, 
  onDeleteSuccess, 
  onProcessSuccess 
}) {
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const fileInputRef = useRef(null);

  // SVG Icons
  const FileTextIcon = () => (
    <svg className="file-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
      <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
    </svg>
  );

  const TrashIcon = () => (
    <svg width="16" height="16" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
      <path strokeLinecap="round" strokeLinejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
    </svg>
  );

  const CloudUploadIcon = () => (
    <svg className="upload-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
      <path strokeLinecap="round" strokeLinejoin="round" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
    </svg>
  );

  const SpinnerIcon = () => (
    <svg className="animate-spin" width="18" height="18" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="3">
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path>
    </svg>
  );

  const formatSize = (bytes) => {
    if (bytes === 0) return "0 Bytes";
    const k = 1024;
    const sizes = ["Bytes", "KB", "MB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + " " + sizes[i];
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setDragOver(true);
  };

  const handleDragLeave = () => {
    setDragOver(false);
  };

  const handleDrop = async (e) => {
    e.preventDefault();
    setDragOver(false);
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      await uploadFiles(files);
    }
  };

  const handleFileSelect = async (e) => {
    const files = e.target.files;
    if (files.length > 0) {
      await uploadFiles(files);
    }
  };

  const uploadFiles = async (files) => {
    setUploading(true);
    setErrorMessage("");
    try {
      await onUploadSuccess(files);
    } catch (err) {
      setErrorMessage(err.message || "Failed to upload files");
    } finally {
      setUploading(false);
    }
  };

  const handleProcess = async () => {
    setProcessing(true);
    setErrorMessage("");
    try {
      await onProcessSuccess();
    } catch (err) {
      setErrorMessage(err.message || "Failed to process files");
    } finally {
      setProcessing(false);
    }
  };

  const handleDelete = async (filename) => {
    setErrorMessage("");
    try {
      await onDeleteSuccess(filename);
    } catch (err) {
      setErrorMessage(err.message || "Failed to delete file");
    }
  };

  // Check if we have files that are not indexed
  const hasPendingFiles = documents.some(doc => !doc.indexed);

  return (
    <div className="document-section">
      <div className="section-label">Knowledge Base</div>
      
      {errorMessage && (
        <div style={{ color: "var(--danger)", fontSize: "0.8rem", padding: "8px", background: "rgba(239, 68, 68, 0.08)", borderRadius: "var(--radius-sm)" }}>
          {errorMessage}
        </div>
      )}

      {/* Drag & Drop Upload Zone */}
      <div 
        className={`upload-area ${dragOver ? "drag-over" : ""}`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current.click()}
      >
        <input 
          type="file" 
          ref={fileInputRef} 
          style={{ display: "none" }} 
          multiple 
          accept=".pdf,.docx,.txt,.csv,.md,.markdown"
          onChange={handleFileSelect}
        />
        {uploading ? (
          <>
            <SpinnerIcon />
            <div className="upload-text">Uploading documents...</div>
          </>
        ) : (
          <>
            <CloudUploadIcon />
            <div className="upload-text">Drag files here or click to browse</div>
            <div className="upload-subtext">Supports PDF, DOCX, TXT, CSV, MD</div>
          </>
        )}
      </div>

      {/* File List */}
      <div className="file-list">
        {documents.length === 0 ? (
          <div style={{ textAlign: "center", fontSize: "0.8rem", color: "var(--text-muted)", padding: "16px 0" }}>
            No documents uploaded yet
          </div>
        ) : (
          documents.map((doc) => (
            <div key={doc.filename} className="file-item">
              <div className="file-info">
                <FileTextIcon />
                <div style={{ display: "flex", flexDirection: "column", gap: "2px", minWidth: 0 }}>
                  <span className="file-name" title={doc.filename}>{doc.filename}</span>
                  <span style={{ fontSize: "0.65rem", color: "var(--text-muted)" }}>
                    {formatSize(doc.size)}
                  </span>
                </div>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                <span className={`file-status-badge ${doc.indexed ? "indexed" : "pending"}`}>
                  {doc.indexed ? "Indexed" : "Pending"}
                </span>
                <button 
                  className="file-delete-btn"
                  onClick={() => handleDelete(doc.filename)}
                  title="Delete File"
                >
                  <TrashIcon />
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Process Button */}
      {documents.length > 0 && (
        <button 
          className="process-btn"
          onClick={handleProcess}
          disabled={processing || uploading}
        >
          {processing ? (
            <>
              <SpinnerIcon />
              <span>Indexing...</span>
            </>
          ) : (
            <>
              <svg width="18" height="18" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                <path strokeLinecap="round" strokeLinejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 1121.21 8H18.5M7 16h.01M7 20h.01M11 16h.01M11 20h.01M15 16h.01M15 20h.01M19 16h.01M19 20h.01M6 16H3.6c-.22 0-.4-.18-.4-.4V12.4c0-.22.18-.4.4-.4H6m4 4H7.6c-.22 0-.4-.18-.4-.4V12.4c0-.22.18-.4.4-.4H10m4 4h-2.4c-.22 0-.4-.18-.4-.4V12.4c0-.22.18-.4.4-.4H14m4 4h-2.4c-.22 0-.4-.18-.4-.4V12.4c0-.22.18-.4.4-.4H18" />
              </svg>
              <span>{hasPendingFiles ? "Process & Index" : "Re-Index Documents"}</span>
            </>
          )}
        </button>
      )}
    </div>
  );
}
