"""
PDF text extraction module.
"""
import logging

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_path: str) -> dict:
    """
    Extract text from a PDF file.

    Returns:
        {"success": True, "text": "extracted text", "page_count": int}
        or
        {"success": False, "error": "error message"}
    """
    try:
        from PyPDF2 import PdfReader

        reader = PdfReader(file_path)

        if len(reader.pages) == 0:
            return {"success": False, "error": "PDF has no pages."}

        text_parts = []
        for i, page in enumerate(reader.pages):
            try:
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    text_parts.append(page_text)
            except Exception as e:
                logger.warning(f"Failed to extract text from page {i+1}: {e}")

        full_text = "\n\n".join(text_parts)

        if not full_text.strip():
            return {"success": False, "error": "No extractable text found in PDF. The PDF might be image-based."}

        return {
            "success": True,
            "text": full_text,
            "page_count": len(reader.pages)
        }

    except Exception as e:
        logger.error(f"PDF extraction error: {e}")
        return {"success": False, "error": f"Failed to process PDF: {str(e)}"}


def validate_pdf(file_path: str, max_size_mb: int = 50) -> dict:
    """
    Validate a PDF file.

    Returns:
        {"valid": True} or {"valid": False, "error": "reason"}
    """
    import os

    if not os.path.exists(file_path):
        return {"valid": False, "error": "File not found."}

    if not file_path.lower().endswith('.pdf'):
        return {"valid": False, "error": "Only PDF files are supported."}

    file_size = os.path.getsize(file_path)
    if file_size == 0:
        return {"valid": False, "error": "File is empty."}

    if file_size > max_size_mb * 1024 * 1024:
        return {"valid": False, "error": f"File exceeds {max_size_mb}MB limit."}

    try:
        from PyPDF2 import PdfReader
        reader = PdfReader(file_path)
        if len(reader.pages) == 0:
            return {"valid": False, "error": "PDF has no pages."}
        return {"valid": True}
    except Exception as e:
        return {"valid": False, "error": f"Corrupt or invalid PDF: {str(e)}"}
