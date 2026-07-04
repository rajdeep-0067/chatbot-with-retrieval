import os
import json
import logging
from typing import List, Dict, Any, AsyncGenerator
from sentence_transformers import SentenceTransformer
from openai import AsyncOpenAI

from backend.config import settings
from backend.vectorstore.vector_store import VectorStore

logger = logging.getLogger(__name__)

class RAGService:
    def __init__(self):
        """Initializes the RAG Service with the Embedding Model and Vector Store."""
        logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}...")
        self.embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)
        logger.info("Embedding model loaded successfully.")
        
        self.vector_store = VectorStore(data_dir=settings.DATA_DIR)
        
        # Initialize OpenAI compatible client
        self.llm_client = AsyncOpenAI(
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_API_BASE
        )

    def generate_embedding(self, text: str) -> List[float]:
        """Generates embedding vector for a given text."""
        embedding = self.embedding_model.encode(text)
        return embedding.tolist()

    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generates embedding vectors for a list of texts in batch."""
        embeddings = self.embedding_model.encode(texts, show_progress_bar=False)
        return embeddings.tolist()

    def index_document(self, chunks: List[Dict[str, Any]]):
        """Generates embeddings and adds chunks to the vector store."""
        if not chunks:
            return
        
        texts = [chunk["text"] for chunk in chunks]
        embeddings = self.generate_embeddings_batch(texts)
        self.vector_store.add_documents(chunks, embeddings)

    def delete_document(self, filename: str) -> bool:
        """Deletes a document from the vector store index."""
        return self.vector_store.delete_document(filename)

    def retrieve_context(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """Retrieves top-k context chunks for a query."""
        query_embedding = self.generate_embedding(query)
        return self.vector_store.search(query_embedding, top_k=top_k)

    async def chat_stream(
        self, 
        query: str, 
        history: List[Dict[str, str]] = None,
        top_k: int = None
    ) -> AsyncGenerator[str, None]:
        """
        Retrieves context, formats a prompt, and streams LLM response via SSE.
        Yields JSON strings containing chunk information (citations), source docs, confidence, and text content.
        """
        if history is None:
            history = []
        if top_k is None:
            top_k = settings.RETRIEVAL_TOP_K

        # 1. Retrieve context chunks
        chunks = self.retrieve_context(query, top_k=top_k)
        
        # 2. Compute search confidence score
        # Cosine similarity in flat IP index ranges from -1 to 1.
        # We take the top score (or 0.0 if no chunks found) as raw confidence metric.
        top_score = chunks[0]["score"] if chunks else 0.0
        # Convert to a 0.0 to 1.0 confidence score
        confidence = float(max(0.0, min(1.0, top_score)))
        
        # 3. Format Context Text and Citations List
        context_parts = []
        sources = []
        
        for i, chunk in enumerate(chunks):
            source_name = chunk["metadata"]["source"]
            page = chunk["metadata"].get("page")
            page_info = f", page {page}" if page else ""
            citation_label = f"[{source_name}{page_info}]"
            
            context_parts.append(
                f"Document Source: {source_name}{page_info}\n"
                f"Content: {chunk['text']}\n"
            )
            
            # Record unique sources for citation references
            source_item = {
                "source": source_name,
                "page": page,
                "score": float(chunk["score"]),
                "snippet": chunk["text"][:150] + "..." if len(chunk["text"]) > 150 else chunk["text"]
            }
            if source_item not in sources:
                sources.append(source_item)

        context_text = "\n".join(context_parts)

        # 4. Craft Prompt
        system_instructions = (
            "You are a helpful assistant answering user questions using only the retrieved document context.\n"
            "If the context does not contain the information to answer, respond with exactly: "
            "'I couldn't find this information in the uploaded documents.'\n"
            "Do not make up facts, guess, or use any outside knowledge.\n"
            "Cite the source document and page number inline whenever you state a fact from it (e.g. [document.pdf, page 2] or [data.txt])."
        )
        
        # Formulate messages list
        messages = [
            {"role": "system", "content": system_instructions}
        ]
        
        # Add conversation history
        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})
            
        # Add user question with context
        user_message_content = (
            f"Context Information:\n"
            f"---------------------\n"
            f"{context_text}\n"
            f"---------------------\n"
            f"User Question: {query}\n"
        )
        messages.append({"role": "user", "content": user_message_content})

        # 5. Send initial SSE packet with references (sources) and confidence score
        meta_packet = {
            "type": "meta",
            "sources": sources,
            "confidence": confidence
        }
        yield f"data: {json.dumps(meta_packet)}\n\n"

        # 6. Call LLM API and stream content
        try:
            stream = await self.llm_client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=messages,
                stream=True,
                temperature=0.0  # Zero temperature for factual/deterministic RAG
            )
            
            async for chunk in stream:
                token = chunk.choices[0].delta.content
                if token:
                    content_packet = {
                        "type": "content",
                        "content": token
                    }
                    yield f"data: {json.dumps(content_packet)}\n\n"
                    
        except Exception as e:
            logger.error(f"Error calling LLM: {e}")
            error_packet = {
                "type": "error",
                "content": f"LLM Generation Error: {str(e)}"
            }
            yield f"data: {json.dumps(error_packet)}\n\n"
            
        yield "data: [DONE]\n\n"
