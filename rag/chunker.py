"""
Text chunking module for RAG pipeline.
"""
import re


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list:
    """
    Split text into overlapping chunks for embedding.

    Args:
        text: Input text
        chunk_size: Target characters per chunk
        overlap: Number of overlapping characters between chunks

    Returns:
        List of text chunks
    """
    if not text or not text.strip():
        return []

    # Clean text
    text = _clean_text(text)

    if len(text) <= chunk_size:
        return [text]

    # Split by sentences first
    raw_sentences = _split_sentences(text)

    # Break any sentences longer than chunk_size into sub-chunks
    sentences = []
    for s in raw_sentences:
        if len(s) <= chunk_size:
            sentences.append(s)
        else:
            words = s.split()
            cur = ""
            for w in words:
                if len(cur) + len(w) + (1 if cur else 0) <= chunk_size:
                    cur += (" " + w if cur else w)
                else:
                    if cur:
                        sentences.append(cur)
                    cur = w
            if cur:
                sentences.append(cur)

    chunks = []
    current_chunk = ""

    for sentence in sentences:
        needed_len = len(current_chunk) + len(sentence) + (1 if current_chunk else 0)
        if needed_len <= chunk_size:
            current_chunk += (" " + sentence if current_chunk else sentence)
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())
            # Start new chunk with overlap
            if overlap > 0 and current_chunk:
                overlap_text = current_chunk[-overlap:].strip()
                current_chunk = (overlap_text + " " + sentence).strip() if overlap_text else sentence
            else:
                current_chunk = sentence

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks


def _clean_text(text: str) -> str:
    """Clean extracted text."""
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove special characters but keep basic punctuation
    text = re.sub(r'[^\w\s.,;:!?\'\"()\-/=+*%#@&]', '', text)
    return text.strip()


def _split_sentences(text: str) -> list:
    """Split text into sentences."""
    # Simple sentence splitting
    sentences = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in sentences if s.strip()]
