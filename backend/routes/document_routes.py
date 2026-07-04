import os
import shutil
import logging
from typing import List, Dict, Any
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks

from backend.config import settings
from backend.services.document_service import DocumentService
from backend.services.rag_service import RAGService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/documents", tags=["documents"])

# Shared service instances
doc_service = DocumentService()
# RAGService will be instantiated when the router is first loaded,
# or dynamically so the FastAPI app starts quickly.
rag_service = None

def get_rag_service():
    global rag_service
    if rag_service is None:
        rag_service = RAGService()
    return rag_service

@router.post("/upload")
async def upload_documents(files: List[UploadFile] = File(...)):
    """Uploads document files to the server's uploads folder."""
    uploaded_files = []
    
    # Supported file extensions
    allowed_extensions = {".pdf", ".docx", ".txt", ".csv", ".md", ".markdown"}
    
    for file in files:
        ext = os.path.splitext(file.filename.lower())[1]
        if ext not in allowed_extensions:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file type for {file.filename}. Allowed: PDF, DOCX, TXT, CSV, MD."
            )
            
        file_path = os.path.join(settings.UPLOADS_DIR, file.filename)
        
        try:
            with open(file_path, "wb") as f:
                shutil.copyfileobj(file.file, f)
            
            file_size = os.path.getsize(file_path)
            uploaded_files.append({
                "filename": file.filename,
                "size": file_size,
                "content_type": file.content_type
            })
            logger.info(f"File uploaded successfully: {file.filename}")
        except Exception as e:
            logger.error(f"Failed to upload file {file.filename}: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")
            
    return {"message": "Files uploaded successfully", "files": uploaded_files}

@router.post("/process")
async def process_documents(payload: Dict[str, List[str]] = None):
    """
    Extracts text, chunks, and indexes documents into the vector database.
    If payload is specified with "filenames", indexes those specific files.
    Otherwise, indexes all unindexed files in the uploads folder.
    """
    rag = get_rag_service()
    
    # 1. Determine which files to index
    filenames = payload.get("filenames") if payload else None
    
    if not filenames:
        # Get all files in uploads dir
        if not os.path.exists(settings.UPLOADS_DIR):
            return {"message": "No files found to process", "processed": []}
        filenames = [f for f in os.listdir(settings.UPLOADS_DIR) if os.path.isfile(os.path.join(settings.UPLOADS_DIR, f))]
        
    processed_files = []
    failed_files = []
    
    for filename in filenames:
        file_path = os.path.join(settings.UPLOADS_DIR, filename)
        if not os.path.exists(file_path):
            failed_files.append({"filename": filename, "error": "File not found on disk"})
            continue
            
        try:
            logger.info(f"Processing document: {filename}...")
            
            # Remove any existing index vectors for this document first (to support overwrite/re-index)
            rag.delete_document(filename)
            
            # Extract document pages
            pages = doc_service.extract_document_content(file_path, filename)
            
            # Split into chunks
            chunks = doc_service.split_into_chunks(
                pages, 
                filename, 
                chunk_size=settings.CHUNK_SIZE, 
                chunk_overlap=settings.CHUNK_OVERLAP
            )
            
            # Generate embeddings and add to vector store
            rag.index_document(chunks)
            
            processed_files.append({
                "filename": filename,
                "chunks": len(chunks)
            })
            logger.info(f"Successfully processed document: {filename} into {len(chunks)} chunks.")
            
        except Exception as e:
            logger.error(f"Failed to process document {filename}: {e}")
            failed_files.append({"filename": filename, "error": str(e)})
            
    return {
        "message": "Processing completed", 
        "processed": processed_files, 
        "failed": failed_files
    }

@router.get("")
async def list_documents():
    """Lists all uploaded documents along with their indexing status."""
    rag = get_rag_service()
    
    if not os.path.exists(settings.UPLOADS_DIR):
        return []
        
    files = []
    # Identify what documents are already in the vector database
    indexed_documents = {chunk["metadata"]["source"] for chunk in rag.vector_store.metadata}
    
    for filename in os.listdir(settings.UPLOADS_DIR):
        file_path = os.path.join(settings.UPLOADS_DIR, filename)
        if os.path.isfile(file_path):
            stat = os.stat(file_path)
            files.append({
                "filename": filename,
                "size": stat.st_size,
                "last_modified": stat.st_mtime,
                "indexed": filename in indexed_documents
            })
            
    return files

@router.delete("/{filename}")
async def delete_document(filename: str):
    """Deletes the document file and removes its vectors from the database."""
    rag = get_rag_service()
    file_path = os.path.join(settings.UPLOADS_DIR, filename)
    
    # Try deleting physical file
    file_deleted = False
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
            file_deleted = True
            logger.info(f"Deleted file from disk: {file_path}")
        except Exception as e:
            logger.error(f"Failed to delete file from disk {filename}: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to delete file from disk: {e}")
            
    # Delete from vector store
    vectors_deleted = rag.delete_document(filename)
    
    if not file_deleted and not vectors_deleted:
        raise HTTPException(status_code=404, detail="Document not found on disk or vector store")
        
    return {
        "message": "Document deleted successfully", 
        "filename": filename,
        "disk_deleted": file_deleted,
        "vector_deleted": vectors_deleted
    }
