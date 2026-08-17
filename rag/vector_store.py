"""
FAISS vector store for storing and retrieving document embeddings.
"""
import os
import json
import logging
import numpy as np

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VECTOR_STORE_DIR = os.path.join(BASE_DIR, "data", "vector_store")
os.makedirs(VECTOR_STORE_DIR, exist_ok=True)


class VectorStore:
    """FAISS-based vector store for document chunks."""

    def __init__(self, store_id: str):
        self.store_id = store_id
        self.index = None
        self.chunks = []
        self.metadata = []
        self.dimension = None
        self._store_path = os.path.join(VECTOR_STORE_DIR, store_id)
        os.makedirs(self._store_path, exist_ok=True)

    def add_documents(self, chunks: list, embeddings: np.ndarray,
                      metadata: list = None):
        """Add document chunks with their embeddings to the store."""
        try:
            import faiss

            if embeddings.size == 0:
                return

            self.dimension = embeddings.shape[1]

            if self.index is None:
                self.index = faiss.IndexFlatIP(self.dimension)  # Inner product (cosine-like for normalized)

            # Normalize embeddings for cosine similarity
            norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
            norms[norms == 0] = 1
            normalized = embeddings / norms

            self.index.add(normalized)
            self.chunks.extend(chunks)

            if metadata:
                self.metadata.extend(metadata)
            else:
                self.metadata.extend([{} for _ in chunks])

            self._save()
            logger.info(f"Added {len(chunks)} chunks to vector store '{self.store_id}'")

        except ImportError:
            logger.error("FAISS not installed. RAG retrieval unavailable.")
        except Exception as e:
            logger.error(f"Error adding to vector store: {e}")

    def search(self, query_embedding: np.ndarray, top_k: int = 5) -> list:
        """
        Search for similar chunks.

        Returns list of {"chunk": str, "score": float, "metadata": dict}
        """
        if self.index is None or self.index.ntotal == 0:
            self._load()

        if self.index is None or self.index.ntotal == 0:
            return []

        try:
            # Normalize query
            norm = np.linalg.norm(query_embedding)
            if norm > 0:
                query_embedding = query_embedding / norm

            if query_embedding.ndim == 1:
                query_embedding = query_embedding.reshape(1, -1)

            # Ensure dimension matches
            if query_embedding.shape[1] != self.dimension:
                # Pad or truncate
                if query_embedding.shape[1] < self.dimension:
                    padding = np.zeros((1, self.dimension - query_embedding.shape[1]), dtype='float32')
                    query_embedding = np.concatenate([query_embedding, padding], axis=1)
                else:
                    query_embedding = query_embedding[:, :self.dimension]

            k = min(top_k, self.index.ntotal)
            scores, indices = self.index.search(query_embedding, k)

            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < len(self.chunks) and idx >= 0:
                    results.append({
                        "chunk": self.chunks[idx],
                        "score": float(score),
                        "metadata": self.metadata[idx] if idx < len(self.metadata) else {}
                    })

            return results

        except Exception as e:
            logger.error(f"Search error: {e}")
            return []

    def _save(self):
        """Save the vector store to disk."""
        try:
            import faiss

            if self.index is not None:
                index_path = os.path.join(self._store_path, "index.faiss")
                faiss.write_index(self.index, index_path)

            meta_path = os.path.join(self._store_path, "metadata.json")
            with open(meta_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "chunks": self.chunks,
                    "metadata": self.metadata,
                    "dimension": self.dimension
                }, f, ensure_ascii=False)

        except Exception as e:
            logger.error(f"Failed to save vector store: {e}")

    def _load(self):
        """Load the vector store from disk."""
        try:
            import faiss

            index_path = os.path.join(self._store_path, "index.faiss")
            meta_path = os.path.join(self._store_path, "metadata.json")

            if os.path.exists(index_path) and os.path.exists(meta_path):
                self.index = faiss.read_index(index_path)

                with open(meta_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.chunks = data.get("chunks", [])
                    self.metadata = data.get("metadata", [])
                    self.dimension = data.get("dimension")

        except Exception as e:
            logger.error(f"Failed to load vector store: {e}")

    def clear(self):
        """Clear the vector store."""
        self.index = None
        self.chunks = []
        self.metadata = []
        self.dimension = None

        import shutil
        if os.path.exists(self._store_path):
            shutil.rmtree(self._store_path)
        os.makedirs(self._store_path, exist_ok=True)

    @property
    def size(self) -> int:
        """Number of chunks in the store."""
        if self.index is None:
            self._load()
        return self.index.ntotal if self.index else 0
