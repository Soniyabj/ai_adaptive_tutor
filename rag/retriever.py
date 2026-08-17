"""
RAG retriever: orchestrates PDF processing, embedding, and retrieval.
"""
import os
import logging
from rag.pdf_processor import extract_text_from_pdf, validate_pdf
from rag.chunker import chunk_text
from rag.embeddings import generate_embeddings, generate_query_embedding
from rag.vector_store import VectorStore

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_DIR = os.path.join(BASE_DIR, "data", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Cache of vector stores per student
_stores = {}


def get_store(student_id: int) -> VectorStore:
    """Get or create a vector store for a student."""
    store_id = f"student_{student_id}"
    if store_id not in _stores:
        _stores[store_id] = VectorStore(store_id)
    return _stores[store_id]


def process_document(file_path: str, student_id: int, subject: str = "") -> dict:
    """
    Process a PDF document: extract text, chunk, embed, store.

    Returns:
        {"success": True, "chunk_count": int, "page_count": int}
    """
    # Validate
    validation = validate_pdf(file_path)
    if not validation["valid"]:
        return {"success": False, "error": validation["error"]}

    # Extract text
    extraction = extract_text_from_pdf(file_path)
    if not extraction["success"]:
        return {"success": False, "error": extraction["error"]}

    text = extraction["text"]
    page_count = extraction["page_count"]

    # Chunk
    chunks = chunk_text(text, chunk_size=500, overlap=50)
    if not chunks:
        return {"success": False, "error": "No text chunks could be created from the document."}

    # Generate embeddings
    embeddings = generate_embeddings(chunks)
    if embeddings.size == 0:
        return {"success": False, "error": "Failed to generate embeddings."}

    # Store
    store = get_store(student_id)
    metadata = [{"source": os.path.basename(file_path), "subject": subject} for _ in chunks]
    store.add_documents(chunks, embeddings, metadata)

    return {
        "success": True,
        "chunk_count": len(chunks),
        "page_count": page_count,
        "message": f"Successfully processed {page_count} pages into {len(chunks)} chunks."
    }


def retrieve_context(query: str, student_id: int, top_k: int = 5) -> str:
    """
    Retrieve relevant context from the student's documents.

    Returns:
        Combined context string (or empty string if no relevant content).
    """
    store = get_store(student_id)
    if store.size == 0:
        return ""

    try:
        query_emb = generate_query_embedding(query)
        results = store.search(query_emb, top_k=top_k)

        if not results:
            return ""

        # Combine relevant chunks
        context_parts = []
        for r in results:
            if r["score"] > 0.1:  # Minimum relevance threshold
                context_parts.append(r["chunk"])

        return "\n\n".join(context_parts)

    except Exception as e:
        logger.error(f"Retrieval error: {e}")
        return ""


def save_uploaded_file(uploaded_file, student_id: int) -> str:
    """
    Save an uploaded file to the uploads directory.

    Returns the saved file path.
    """
    student_dir = os.path.join(UPLOAD_DIR, str(student_id))
    os.makedirs(student_dir, exist_ok=True)

    file_path = os.path.join(student_dir, uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    return file_path
