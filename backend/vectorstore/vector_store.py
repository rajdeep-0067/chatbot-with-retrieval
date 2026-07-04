import os
import json
import logging
from typing import List, Dict, Any, Tuple
import numpy as np

logger = logging.getLogger(__name__)

# Try importing FAISS, fallback to pure numpy if unavailable
try:
    import faiss
    FAISS_AVAILABLE = True
    logger.info("FAISS vector database library is available.")
except ImportError:
    FAISS_AVAILABLE = False
    logger.warning("FAISS not found. Falling back to custom NumPy-based vector store.")

class VectorStore:
    def __init__(self, data_dir: str, dimension: int = 384):
        """
        Initializes the Vector Store.
        dimension is 384 for all-MiniLM-L6-v2 by default.
        """
        self.data_dir = data_dir
        self.dimension = dimension
        self.index_path = os.path.join(data_dir, "vector_index.faiss")
        self.metadata_path = os.path.join(data_dir, "metadata.json")
        self.fallback_vectors_path = os.path.join(data_dir, "vectors.npy")
        
        # In-memory database state
        self.metadata: List[Dict[str, Any]] = []
        self.vectors: Optional[np.ndarray] = None  # Used in fallback mode
        self.faiss_index = None                    # Used in FAISS mode
        
        self.load()

    def _normalize_vectors(self, vectors: np.ndarray) -> np.ndarray:
        """Normalizes vectors to unit length for Cosine Similarity."""
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        # Avoid division by zero
        norms[norms == 0] = 1.0
        return vectors / norms

    def load(self):
        """Loads index and metadata from disk."""
        os.makedirs(self.data_dir, exist_ok=True)
        
        # Load metadata
        if os.path.exists(self.metadata_path):
            try:
                with open(self.metadata_path, 'r', encoding='utf-8') as f:
                    self.metadata = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load vector store metadata: {e}")
                self.metadata = []
        else:
            self.metadata = []

        # Load FAISS index if FAISS is available
        if FAISS_AVAILABLE:
            if os.path.exists(self.index_path) and len(self.metadata) > 0:
                try:
                    self.faiss_index = faiss.read_index(self.index_path)
                    logger.info("Successfully loaded FAISS index from disk.")
                    return
                except Exception as e:
                    logger.error(f"Failed to read FAISS index from disk: {e}. Re-initializing.")
            
            # Create a new FAISS Flat Inner Product index (returns cosine similarity if normalized)
            self.faiss_index = faiss.IndexFlatIP(self.dimension)
            logger.info("Initialized a new FAISS index.")
        
        # Load numpy vectors for fallback mode
        else:
            if os.path.exists(self.fallback_vectors_path) and len(self.metadata) > 0:
                try:
                    self.vectors = np.load(self.fallback_vectors_path)
                    logger.info(f"Successfully loaded {self.vectors.shape[0]} vectors in fallback mode.")
                    return
                except Exception as e:
                    logger.error(f"Failed to load numpy vectors from disk: {e}.")
            
            self.vectors = np.empty((0, self.dimension), dtype=np.float32)
            logger.info("Initialized empty vector storage in fallback mode.")

    def save(self):
        """Saves current state of index/vectors and metadata to disk."""
        os.makedirs(self.data_dir, exist_ok=True)
        
        # Save metadata
        try:
            with open(self.metadata_path, 'w', encoding='utf-8') as f:
                json.dump(self.metadata, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Failed to save metadata: {e}")

        # Save index or vectors
        if FAISS_AVAILABLE and self.faiss_index is not None:
            try:
                faiss.write_index(self.faiss_index, self.index_path)
                logger.info("Successfully saved FAISS index to disk.")
            except Exception as e:
                logger.error(f"Failed to save FAISS index: {e}")
        else:
            if self.vectors is not None:
                try:
                    np.save(self.fallback_vectors_path, self.vectors)
                    logger.info("Successfully saved numpy vectors to disk.")
                except Exception as e:
                    logger.error(f"Failed to save numpy vectors: {e}")

    def add_documents(self, chunks: List[Dict[str, Any]], embeddings: np.ndarray):
        """
        Appends chunks and their corresponding embeddings to the vector store.
        embeddings shape: (num_chunks, dimension)
        """
        if len(chunks) == 0:
            return
            
        embeddings = np.array(embeddings, dtype=np.float32)
        embeddings = self._normalize_vectors(embeddings)
        
        # Add to metadata
        self.metadata.extend(chunks)

        if FAISS_AVAILABLE and self.faiss_index is not None:
            self.faiss_index.add(embeddings)
            logger.info(f"Added {len(chunks)} items to FAISS index.")
        else:
            if self.vectors is None or self.vectors.shape[0] == 0:
                self.vectors = embeddings
            else:
                self.vectors = np.vstack([self.vectors, embeddings])
            logger.info(f"Added {len(chunks)} items to NumPy vector store.")
            
        self.save()

    def search(self, query_embedding: np.ndarray, top_k: int = 4) -> List[Dict[str, Any]]:
        """
        Performs Cosine Similarity search on the vector store.
        Returns a list of dictionaries with matching text, metadata, and 'score'.
        """
        if len(self.metadata) == 0:
            return []

        query_embedding = np.array(query_embedding, dtype=np.float32).reshape(1, -1)
        query_embedding = self._normalize_vectors(query_embedding)

        top_k = min(top_k, len(self.metadata))
        results = []

        if FAISS_AVAILABLE and self.faiss_index is not None:
            # FAISS inner product search
            scores, indices = self.faiss_index.search(query_embedding, top_k)
            for score, idx in zip(scores[0], indices[0]):
                if idx < 0 or idx >= len(self.metadata):
                    continue
                item = self.metadata[idx].copy()
                # Map score (cosine similarity)
                item["score"] = float(score)
                results.append(item)
        else:
            # Manual NumPy Cosine Similarity calculation
            if self.vectors is not None and self.vectors.shape[0] > 0:
                # Shape of self.vectors is (N, D), query is (1, D)
                scores = np.dot(self.vectors, query_embedding.T).flatten()  # Cosine similarities
                top_indices = np.argsort(scores)[::-1][:top_k]
                
                for idx in top_indices:
                    item = self.metadata[idx].copy()
                    item["score"] = float(scores[idx])
                    results.append(item)

        return results

    def delete_document(self, filename: str) -> bool:
        """
        Deletes all vector store entries matching a specific document filename.
        Rebuilds the index to reflect changes.
        """
        # Identify indices to keep
        keep_indices = [i for i, chunk in enumerate(self.metadata) if chunk["metadata"]["source"] != filename]
        
        # If no changes, return false
        if len(keep_indices) == len(self.metadata):
            logger.info(f"No vectors found for document: {filename} to delete.")
            return False

        # Gather remaining metadata
        remaining_metadata = [self.metadata[i] for i in keep_indices]
        
        # Re-extract vectors for the remaining documents
        if FAISS_AVAILABLE and self.faiss_index is not None:
            # FAISS doesn't support easy slicing of indices or deletion, so we rebuild the index from scratch.
            # We first extract all vectors from FAISS.
            num_total = len(self.metadata)
            if num_total > 0:
                # Reconstruct vectors that we want to keep
                remaining_vectors = []
                for i in keep_indices:
                    vec = self.faiss_index.reconstruct(i)
                    remaining_vectors.append(vec)
                
                # Reinitialize index
                self.faiss_index = faiss.IndexFlatIP(self.dimension)
                if remaining_vectors:
                    self.faiss_index.add(np.array(remaining_vectors, dtype=np.float32))
            else:
                self.faiss_index = faiss.IndexFlatIP(self.dimension)
        else:
            if self.vectors is not None and self.vectors.shape[0] > 0:
                if keep_indices:
                    self.vectors = self.vectors[keep_indices]
                else:
                    self.vectors = np.empty((0, self.dimension), dtype=np.float32)

        self.metadata = remaining_metadata
        self.save()
        logger.info(f"Deleted vectors for document: {filename}. Rebuilt index.")
        return True
