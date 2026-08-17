"""
Authentication module: registration, login, password hashing.
"""
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.orm import Session
from backend.models import User


def hash_password(password: str) -> str:
    """Hash a password using Werkzeug's PBKDF2."""
    return generate_password_hash(password, method="pbkdf2:sha256", salt_length=16)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its hash."""
    return check_password_hash(password_hash, password)


def register_user(db: Session, name: str, email: str, password: str,
                  course: str = "", semester: str = "") -> dict:
    """Register a new user. Returns dict with success status and message."""
    # Validate inputs
    if not name or not name.strip():
        return {"success": False, "message": "Name is required."}
    if not email or not email.strip():
        return {"success": False, "message": "Email is required."}
    if not password or len(password) < 6:
        return {"success": False, "message": "Password must be at least 6 characters."}
    if "@" not in email or "." not in email:
        return {"success": False, "message": "Please enter a valid email address."}

    email = email.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        return {"success": False, "message": "An account with this email already exists."}

    user = User(
        name=name.strip(),
        email=email,
        password_hash=hash_password(password),
        course=course.strip(),
        semester=semester.strip()
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"success": True, "message": "Registration successful!", "user_id": user.id}


def login_user(db: Session, email: str, password: str) -> dict:
    """Authenticate a user. Returns dict with success status, message, and user data."""
    if not email or not password:
        return {"success": False, "message": "Email and password are required."}

    email = email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user:
        return {"success": False, "message": "Invalid email or password."}
    if not verify_password(password, user.password_hash):
        return {"success": False, "message": "Invalid email or password."}

    return {
        "success": True,
        "message": "Login successful!",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "course": user.course,
            "semester": user.semester,
            "preferred_language": user.preferred_language
        }
    }


def update_profile(db: Session, user_id: int, **kwargs) -> dict:
    """Update user profile fields."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return {"success": False, "message": "User not found."}

    allowed_fields = ["name", "course", "semester", "preferred_language"]
    for key, value in kwargs.items():
        if key in allowed_fields and value is not None:
            setattr(user, key, value.strip() if isinstance(value, str) else value)

    db.commit()
    return {"success": True, "message": "Profile updated successfully."}


def change_password(db: Session, user_id: int, old_password: str, new_password: str) -> dict:
    """Change user password."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return {"success": False, "message": "User not found."}
    if not verify_password(old_password, user.password_hash):
        return {"success": False, "message": "Current password is incorrect."}
    if len(new_password) < 6:
        return {"success": False, "message": "New password must be at least 6 characters."}

    user.password_hash = hash_password(new_password)
    db.commit()
    return {"success": True, "message": "Password changed successfully."}
