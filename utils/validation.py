"""
Input validation utilities.
"""
import re


def validate_email(email: str) -> bool:
    """Validate email format."""
    if not email:
        return False
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email.strip()))


def validate_password(password: str) -> tuple:
    """Validate password strength. Returns (is_valid, message)."""
    if not password:
        return False, "Password is required."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    return True, "Password is valid."


def sanitize_input(text: str, max_length: int = 5000) -> str:
    """Sanitize user input."""
    if not text:
        return ""
    text = text.strip()
    if len(text) > max_length:
        text = text[:max_length]
    return text


def validate_quiz_answer(answer: str) -> bool:
    """Validate a quiz answer (A, B, C, or D)."""
    return answer and answer.upper() in ['A', 'B', 'C', 'D']
