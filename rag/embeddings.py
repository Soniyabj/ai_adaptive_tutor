"""
Embedding generation for RAG using sentence-transformers or simple TF-IDF fallback.
"""
import numpy as np
import logging
import hashlib
import os
import json

logger = logging.getLogger(__name__)

_embedder = None
_embed_type = None


def _init_embedder():
    """Initialize the embedding model."""
    global _embedder, _embed_type

    if _embedder is not None:
        return

    # Try sentence-transformers first
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        _embedder = TfidfVectorizer(max_features=384, stop_words='english')
        _embed_type = "tfidf"
        logger.info("Using TF-IDF embeddings")
    except Exception as e:
        logger.error(f"Failed to initialize embedder: {e}")
        _embed_type = "hash"


def generate_embeddings(texts: list) -> np.ndarray:
    """
    Generate embeddings for a list of texts.

    Returns numpy array of shape (n_texts, embedding_dim)
    """
    _init_embedder()

    if not texts:
        return np.array([])

    if _embed_type == "tfidf":
        try:
            embeddings = _embedder.fit_transform(texts).toarray()
            return embeddings.astype('float32')
        except Exception as e:
            logger.error(f"TF-IDF embedding failed: {e}")
            return _hash_embeddings(texts)
    else:
        return _hash_embeddings(texts)


def generate_query_embedding(query: str, fitted_vectorizer=None) -> np.ndarray:
    """Generate embedding for a single query."""
    _init_embedder()

    if _embed_type == "tfidf" and hasattr(_embedder, 'vocabulary_') and _embedder.vocabulary_:
        try:
            embedding = _embedder.transform([query]).toarray()
            return embedding.astype('float32')
        except Exception:
            return _hash_embeddings([query])
    else:
        return _hash_embeddings([query])


def _hash_embeddings(texts: list, dim: int = 384) -> np.ndarray:
    """Fallback: generate simple hash-based embeddings."""
    embeddings = []
    for text in texts:
        # Create a deterministic but distributed embedding using hash
        hash_val = hashlib.md5(text.encode()).hexdigest()
        # Convert hex to numbers
        nums = [int(hash_val[i:i+2], 16) / 255.0 for i in range(0, len(hash_val), 2)]
        # Extend to required dimension
        embedding = nums * (dim // len(nums) + 1)
        embeddings.append(embedding[:dim])
    return np.array(embeddings, dtype='float32')
