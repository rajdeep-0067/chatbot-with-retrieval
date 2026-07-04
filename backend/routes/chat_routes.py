import logging
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from backend.routes.document_routes import get_rag_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["chat"])

class ChatMessage(BaseModel):
    role: str = Field(description="The role of the message author: 'user' or 'assistant'.")
    content: str = Field(description="The content of the message.")

class ChatRequest(BaseModel):
    query: str = Field(description="The user's query.")
    history: List[ChatMessage] = Field(default_factory=list, description="The list of previous messages in the conversation.")
    top_k: Optional[int] = Field(default=None, description="Number of document chunks to retrieve.")

@router.post("")
async def chat(request: ChatRequest):
    """
    RAG chat endpoint. Accepts a user query and history,
    performs vector retrieval, and streams back the LLM answer with sources.
    """
    rag = get_rag_service()
    
    # Format history into List[Dict[str, str]] for internal use
    history_list = [{"role": msg.role, "content": msg.content} for msg in request.history]
    
    try:
        # Chat stream returns an async generator yielding SSE formatting
        stream = rag.chat_stream(
            query=request.query,
            history=history_list,
            top_k=request.top_k
        )
        
        return StreamingResponse(
            stream, 
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Content-Type": "text/event-stream"
            }
        )
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=f"Internal Server Error in chat execution: {e}")
