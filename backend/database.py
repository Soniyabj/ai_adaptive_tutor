"""
Database setup and session management using SQLAlchemy.
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

DATABASE_URL = f"sqlite:///{os.path.join(DATA_DIR, 'tutor.db')}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False}, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Get a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_session():
    """Get a database session (non-generator)."""
    return SessionLocal()


def init_db():
    """Initialize the database, creating all tables."""
    from backend.models import (User, Subject, Topic, Question, QuizAttempt,
                                 Answer, TopicPerformance, Doubt, GuidedAttempt,
                                 Document, LearningProgress)
    Base.metadata.create_all(bind=engine)
