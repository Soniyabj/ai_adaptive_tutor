"""
SQLAlchemy ORM models for all database tables.
"""
from datetime import datetime, timezone
from sqlalchemy import (Column, Integer, String, Float, Text, DateTime,
                        ForeignKey, Boolean)
from sqlalchemy.orm import relationship
from backend.database import Base


def _utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    course = Column(String(100), default="")
    semester = Column(String(20), default="")
    preferred_language = Column(String(20), default="English")
    created_at = Column(DateTime, default=_utcnow)

    quiz_attempts = relationship("QuizAttempt", back_populates="student")
    topic_performances = relationship("TopicPerformance", back_populates="student")
    doubts = relationship("Doubt", back_populates="student")
    documents = relationship("Document", back_populates="student")
    learning_progress = relationship("LearningProgress", back_populates="student")


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, default="")

    topics = relationship("Topic", back_populates="subject")
    questions = relationship("Question", back_populates="subject")


class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, default="")
    prerequisite_topic_id = Column(Integer, ForeignKey("topics.id"), nullable=True)

    subject = relationship("Subject", back_populates="topics")
    questions = relationship("Question", back_populates="topic")
    performances = relationship("TopicPerformance", back_populates="topic")


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)
    question_text = Column(Text, nullable=False)
    question_type = Column(String(20), default="mcq")
    option_a = Column(String(500), nullable=False)
    option_b = Column(String(500), nullable=False)
    option_c = Column(String(500), nullable=False)
    option_d = Column(String(500), nullable=False)
    correct_answer = Column(String(1), nullable=False)  # A, B, C, or D
    difficulty = Column(String(20), default="medium")  # easy, medium, hard
    explanation = Column(Text, default="")
    source = Column(String(50), default="bank")  # bank or ai_generated
    created_at = Column(DateTime, default=_utcnow)

    subject = relationship("Subject", back_populates="questions")
    topic = relationship("Topic", back_populates="questions")
    answers = relationship("Answer", back_populates="question")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    quiz_type = Column(String(30), default="diagnostic")  # diagnostic, practice, retest
    score = Column(Integer, default=0)
    total_questions = Column(Integer, default=0)
    percentage = Column(Float, default=0.0)
    created_at = Column(DateTime, default=_utcnow)

    student = relationship("User", back_populates="quiz_attempts")
    subject = relationship("Subject")
    answers = relationship("Answer", back_populates="attempt")


class Answer(Base):
    __tablename__ = "answers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    attempt_id = Column(Integer, ForeignKey("quiz_attempts.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    student_answer = Column(String(1), nullable=True)
    correct = Column(Boolean, default=False)
    time_taken = Column(Integer, default=0)  # seconds

    attempt = relationship("QuizAttempt", back_populates="answers")
    question = relationship("Question", back_populates="answers")


class TopicPerformance(Base):
    __tablename__ = "topic_performance"

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)
    attempt_count = Column(Integer, default=0)
    average_score = Column(Float, default=0.0)
    latest_score = Column(Float, default=0.0)
    status = Column(String(20), default="unknown")  # strong, average, weak, unknown
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    student = relationship("User", back_populates="topic_performances")
    topic = relationship("Topic", back_populates="performances")


class Doubt(Base):
    __tablename__ = "doubts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=True)
    question = Column(Text, nullable=False)
    mode = Column(String(20), default="direct")  # direct or guided
    resolved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utcnow)

    student = relationship("User", back_populates="doubts")
    topic = relationship("Topic")
    guided_attempts = relationship("GuidedAttempt", back_populates="doubt")


class GuidedAttempt(Base):
    __tablename__ = "guided_attempts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    doubt_id = Column(Integer, ForeignKey("doubts.id"), nullable=False)
    attempt_number = Column(Integer, default=1)
    hint_number = Column(Integer, default=0)
    student_response = Column(Text, default="")
    ai_evaluation = Column(Text, default="")
    ai_hint = Column(Text, default="")
    is_correct = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utcnow)

    doubt = relationship("Doubt", back_populates="guided_attempts")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    chunk_count = Column(Integer, default=0)
    processed = Column(Boolean, default=False)
    uploaded_at = Column(DateTime, default=_utcnow)

    student = relationship("User", back_populates="documents")
    subject = relationship("Subject")


class LearningProgress(Base):
    __tablename__ = "learning_progress"

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)
    before_score = Column(Float, default=0.0)
    after_score = Column(Float, default=0.0)
    improvement = Column(Float, default=0.0)
    completed = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    student = relationship("User", back_populates="learning_progress")
    topic = relationship("Topic")
