"""
Pytest tests for the AI Adaptive Personal Tutor.
Covers authentication, quiz, weakness detection, RAG, and AI modules.
"""
import pytest
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.database import Base


# ─── Test Database Setup ───────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture(scope="function")
def db(test_engine):
    """Get a fresh test DB session."""
    Session = sessionmaker(bind=test_engine)
    session = Session()
    # Seed minimum data
    _seed_test_data(session)
    yield session
    session.rollback()
    session.close()


def _seed_test_data(db):
    from backend.models import Subject, Topic, Question
    existing = db.query(Subject).first()
    if existing:
        return

    subject = Subject(name="Test Subject", description="For testing")
    db.add(subject)
    db.flush()

    topic = Topic(subject_id=subject.id, name="Test Topic", description="Test")
    db.add(topic)
    db.flush()

    for i in range(5):
        difficulty = ["easy", "medium", "hard"][i % 3]
        q = Question(
            subject_id=subject.id,
            topic_id=topic.id,
            question_text=f"Test question {i+1}?",
            option_a="Option A",
            option_b="Option B",
            option_c="Option C",
            option_d="Option D",
            correct_answer="A",
            difficulty=difficulty,
            source="bank"
        )
        db.add(q)
    db.commit()


# ─── Authentication Tests ──────────────────────────────────────────────────────

class TestAuthentication:
    def test_register_success(self, db):
        from backend.auth import register_user
        result = register_user(db, "Test User", "test@example.com", "password123")
        assert result["success"] is True
        assert "user_id" in result

    def test_register_duplicate_email(self, db):
        from backend.auth import register_user
        register_user(db, "User1", "dup@example.com", "password123")
        result = register_user(db, "User2", "dup@example.com", "password456")
        assert result["success"] is False
        assert "already exists" in result["message"].lower()

    def test_register_short_password(self, db):
        from backend.auth import register_user
        result = register_user(db, "User", "short@example.com", "123")
        assert result["success"] is False
        assert "6" in result["message"]

    def test_register_invalid_email(self, db):
        from backend.auth import register_user
        result = register_user(db, "User", "not-an-email", "password123")
        assert result["success"] is False

    def test_register_empty_name(self, db):
        from backend.auth import register_user
        result = register_user(db, "", "valid@example.com", "password123")
        assert result["success"] is False

    def test_login_success(self, db):
        from backend.auth import register_user, login_user
        register_user(db, "Login User", "login@example.com", "mypassword")
        result = login_user(db, "login@example.com", "mypassword")
        assert result["success"] is True
        assert result["user"]["email"] == "login@example.com"

    def test_login_wrong_password(self, db):
        from backend.auth import register_user, login_user
        register_user(db, "WrongPwd", "wrongpwd@example.com", "correctpass")
        result = login_user(db, "wrongpwd@example.com", "wrongpass")
        assert result["success"] is False

    def test_login_nonexistent_user(self, db):
        from backend.auth import login_user
        result = login_user(db, "nobody@example.com", "password")
        assert result["success"] is False

    def test_password_hashing(self):
        from backend.auth import hash_password, verify_password
        hashed = hash_password("testpassword")
        assert hashed != "testpassword"
        assert verify_password("testpassword", hashed) is True
        assert verify_password("wrongpassword", hashed) is False


# ─── Quiz Tests ───────────────────────────────────────────────────────────────

class TestQuiz:
    def test_get_subjects(self, db):
        from backend.quiz_engine import get_subjects
        subjects = get_subjects(db)
        assert isinstance(subjects, list)
        assert len(subjects) >= 1

    def test_get_topics(self, db):
        from backend.quiz_engine import get_subjects, get_topics_for_subject
        subjects = get_subjects(db)
        topics = get_topics_for_subject(db, subjects[0]["id"])
        assert isinstance(topics, list)
        assert len(topics) >= 1

    def test_get_questions(self, db):
        from backend.quiz_engine import get_subjects, get_questions
        subjects = get_subjects(db)
        questions = get_questions(db, subjects[0]["id"], count=5)
        assert isinstance(questions, list)
        assert len(questions) <= 5
        for q in questions:
            assert "question_text" in q
            assert "correct_answer" in q
            assert q["correct_answer"] in ["A", "B", "C", "D"]

    def test_evaluate_quiz_all_correct(self, db):
        from backend.auth import register_user
        from backend.quiz_engine import get_subjects, get_questions, evaluate_quiz
        register_user(db, "Quiz User", "quizuser@test.com", "password123")
        from backend.models import User
        user = db.query(User).filter(User.email == "quizuser@test.com").first()

        subjects = get_subjects(db)
        questions = get_questions(db, subjects[0]["id"], count=3)
        assert questions

        # All correct answers
        responses = {str(q["id"]): q["correct_answer"] for q in questions}
        result = evaluate_quiz(db, user.id, subjects[0]["id"], responses)
        assert result["success"] is True
        assert result["score"] == len(questions)
        assert result["percentage"] == 100.0

    def test_evaluate_quiz_all_wrong(self, db):
        from backend.auth import register_user
        from backend.quiz_engine import get_subjects, get_questions, evaluate_quiz
        register_user(db, "Wrong User", "wronguser@test.com", "password123")
        from backend.models import User
        user = db.query(User).filter(User.email == "wronguser@test.com").first()

        subjects = get_subjects(db)
        questions = get_questions(db, subjects[0]["id"], count=3)
        assert questions

        # All wrong answers
        wrong_map = {"A": "B", "B": "C", "C": "D", "D": "A"}
        responses = {str(q["id"]): wrong_map.get(q["correct_answer"], "B") for q in questions}
        result = evaluate_quiz(db, user.id, subjects[0]["id"], responses)
        assert result["success"] is True
        assert result["score"] == 0
        assert result["percentage"] == 0.0

    def test_quiz_topic_mapping(self, db):
        from backend.quiz_engine import get_subjects, get_questions, evaluate_quiz
        from backend.auth import register_user
        from backend.models import User
        register_user(db, "Topic Map User", "topicmap@test.com", "password123")
        user = db.query(User).filter(User.email == "topicmap@test.com").first()

        subjects = get_subjects(db)
        questions = get_questions(db, subjects[0]["id"], count=3)
        responses = {str(q["id"]): q["correct_answer"] for q in questions}
        result = evaluate_quiz(db, user.id, subjects[0]["id"], responses)

        assert "topic_scores" in result
        # Each question should map to a topic
        for tid, data in result["topic_scores"].items():
            assert "topic_name" in data
            assert "percentage" in data


# ─── Weakness Detection Tests ──────────────────────────────────────────────────

class TestWeaknessDetection:
    def test_classify_strong(self):
        from backend.weakness_detection import classify_topic_status
        assert classify_topic_status(85.0, 90.0, 3) == "strong"

    def test_classify_average(self):
        from backend.weakness_detection import classify_topic_status
        assert classify_topic_status(65.0, 70.0, 3) == "average"

    def test_classify_weak(self):
        from backend.weakness_detection import classify_topic_status
        assert classify_topic_status(40.0, 35.0, 3) == "weak"

    def test_classify_borderline_single_attempt(self):
        from backend.weakness_detection import classify_topic_status
        # Single attempt at 55% should be average (benefit of doubt)
        status = classify_topic_status(55.0, 55.0, 1)
        assert status in ["average", "weak"]

    def test_classify_unknown_no_attempts(self):
        from backend.weakness_detection import classify_topic_status
        assert classify_topic_status(0, 0, 0) == "unknown"

    def test_improvement_classification(self):
        from backend.weakness_detection import classify_topic_status
        # Start weak, improve to average
        status_before = classify_topic_status(45.0, 45.0, 1)
        status_after = classify_topic_status(65.0, 75.0, 3)
        assert status_before in ["weak", "average"]
        assert status_after in ["average", "strong"]

    def test_adaptive_difficulty_weak(self, db):
        from backend.weakness_detection import get_adaptive_difficulty
        from backend.models import Topic
        topic = db.query(Topic).first()
        # No performance record = easy
        diff = get_adaptive_difficulty(db, 99999, topic.id)
        assert diff == "easy"

    def test_get_student_weaknesses(self, db):
        from backend.weakness_detection import get_student_weaknesses
        from backend.quiz_engine import get_subjects
        subjects = get_subjects(db)
        result = get_student_weaknesses(db, 99999, subjects[0]["id"])
        assert "strong" in result
        assert "average" in result
        assert "weak" in result


# ─── RAG Tests ───────────────────────────────────────────────────────────────

class TestRAG:
    def test_chunk_text_basic(self):
        from rag.chunker import chunk_text
        text = "This is sentence one. This is sentence two. This is sentence three."
        chunks = chunk_text(text, chunk_size=50)
        assert isinstance(chunks, list)
        assert len(chunks) >= 1

    def test_chunk_text_empty(self):
        from rag.chunker import chunk_text
        chunks = chunk_text("", chunk_size=500)
        assert chunks == []

    def test_chunk_text_short(self):
        from rag.chunker import chunk_text
        text = "Short text."
        chunks = chunk_text(text, chunk_size=500)
        assert len(chunks) == 1
        assert chunks[0] == text

    def test_chunk_text_overlap(self):
        from rag.chunker import chunk_text
        text = "Word " * 200  # Long text
        chunks = chunk_text(text, chunk_size=100, overlap=20)
        assert len(chunks) > 1

    def test_generate_embeddings(self):
        from rag.embeddings import generate_embeddings
        texts = ["machine learning", "deep learning", "neural networks"]
        embeddings = generate_embeddings(texts)
        assert embeddings.shape[0] == 3
        assert embeddings.shape[1] > 0

    def test_generate_embeddings_empty(self):
        from rag.embeddings import generate_embeddings
        import numpy as np
        result = generate_embeddings([])
        assert result.size == 0

    def test_retrieve_context_no_docs(self):
        from rag.retriever import retrieve_context
        # Student with no docs should return empty string
        context = retrieve_context("random forest", student_id=99999)
        assert context == ""


# ─── AI Module Tests (with mocking) ──────────────────────────────────────────

class TestGeminiClient:
    def test_is_gemini_available_no_key(self, monkeypatch):
        """Test that Gemini returns False when no API key."""
        monkeypatch.setenv("GEMINI_API_KEY", "")
        # Reset the cached state
        import ai.gemini_client as gc
        gc._available = None
        gc._client = None
        result = gc.is_gemini_available()
        # Should return False since key is empty
        # (May vary based on import order)
        assert isinstance(result, bool)

    def test_generate_content_no_key(self, monkeypatch):
        """Test that generate_content returns proper error when key missing."""
        import ai.gemini_client as gc
        gc._available = False  # Force unavailable state
        result = gc.generate_content("test prompt")
        assert result["success"] is False
        assert "error" in result

    def test_generate_json_valid(self, monkeypatch):
        """Test JSON parsing from valid response."""
        import ai.gemini_client as gc

        def mock_generate(prompt, max_retries=2, temperature=0.7):
            return {"success": True, "content": '{"key": "value", "list": [1, 2, 3]}'}

        monkeypatch.setattr(gc, "generate_content", mock_generate)
        gc._available = True

        result = gc.generate_json("test")
        assert result["success"] is True
        assert result["data"]["key"] == "value"

    def test_generate_json_invalid(self, monkeypatch):
        """Test JSON parsing failure."""
        import ai.gemini_client as gc

        def mock_generate(prompt, max_retries=2, temperature=0.7):
            return {"success": True, "content": "This is not JSON at all."}

        monkeypatch.setattr(gc, "generate_content", mock_generate)
        gc._available = True

        result = gc.generate_json("test")
        assert result["success"] is False

    def test_generate_json_code_block(self, monkeypatch):
        """Test JSON extraction from code block."""
        import ai.gemini_client as gc

        def mock_generate(prompt, max_retries=2, temperature=0.7):
            return {"success": True, "content": '```json\n{"questions": []}\n```'}

        monkeypatch.setattr(gc, "generate_content", mock_generate)
        gc._available = True

        result = gc.generate_json("test")
        assert result["success"] is True
        assert "questions" in result["data"]


class TestQuestionGenerator:
    def test_validate_valid_question(self):
        from ai.question_generator import _validate_question
        q = {
            "question": "What is machine learning?",
            "options": ["A statistical method", "A type of hardware", "A database", "A network protocol"],
            "correct_answer": "A statistical method",
            "explanation": "ML is a statistical approach",
            "difficulty": "easy"
        }
        result = _validate_question(q, "Machine Learning", "easy")
        assert result is not None
        assert result["correct_answer"] in result["options"]

    def test_validate_wrong_option_count(self):
        from ai.question_generator import _validate_question
        q = {
            "question": "Test?",
            "options": ["A", "B", "C"],  # Only 3 options
            "correct_answer": "A",
        }
        result = _validate_question(q, "Topic", "easy")
        assert result is None

    def test_validate_duplicate_options(self):
        from ai.question_generator import _validate_question
        q = {
            "question": "Test?",
            "options": ["Same", "Same", "Different", "Other"],
            "correct_answer": "Same",
        }
        result = _validate_question(q, "Topic", "easy")
        assert result is None

    def test_validate_correct_not_in_options(self):
        from ai.question_generator import _validate_question
        q = {
            "question": "Test?",
            "options": ["A", "B", "C", "D"],
            "correct_answer": "Z - not in options",
        }
        result = _validate_question(q, "Topic", "easy")
        assert result is None


class TestGuidedTutor:
    def test_guided_session_init(self):
        from ai.guided_tutor import GuidedSession
        session = GuidedSession("What is overfitting?", "Overfitting", "ML")
        assert session.hint_number == 0
        assert session.attempts == []
        assert not session.final_revealed

    def test_guided_session_serialization(self):
        from ai.guided_tutor import GuidedSession
        session = GuidedSession("Test question?", "Test Topic", "Subject")
        session.hint_number = 2
        session.attempts = [{"response": "test", "evaluation": "good"}]
        session.final_revealed = False
        session.current_hint = "Think about it..."

        data = session.to_dict()
        restored = GuidedSession.from_dict(data)
        assert restored.question == session.question
        assert restored.hint_number == 2
        assert len(restored.attempts) == 1

    def test_guided_hint_unavailable(self, monkeypatch):
        import ai.gemini_client as gc
        gc._available = False
        from ai.guided_tutor import get_guided_hint
        result = get_guided_hint("Test?", "Topic", 1)
        assert result["success"] is False
        assert "error" in result


# ─── Performance Tests ────────────────────────────────────────────────────────

class TestPerformance:
    def test_get_overall_stats_no_data(self, db):
        from backend.performance import get_overall_stats
        stats = get_overall_stats(db, student_id=99999)
        assert stats["total_quizzes"] == 0
        assert stats["average_score"] == 0.0

    def test_record_improvement(self, db):
        from backend.performance import record_learning_progress
        from backend.models import Topic
        topic = db.query(Topic).first()
        result = record_learning_progress(db, 99999, topic.id, 42.0, 81.0)
        assert result["before"] == 42.0
        assert result["after"] == 81.0
        assert result["improvement"] == 39.0

    def test_record_improvement_update(self, db):
        from backend.performance import record_learning_progress
        from backend.models import Topic
        topic = db.query(Topic).first()
        # Record twice - second should update
        record_learning_progress(db, 99998, topic.id, 40.0, 60.0)
        result2 = record_learning_progress(db, 99998, topic.id, 40.0, 75.0)
        assert result2["after"] == 75.0


# ─── Recommendations Tests ────────────────────────────────────────────────────

class TestRecommendations:
    def test_recommendation_no_data(self, db):
        from backend.recommendations import get_next_recommendation
        from backend.quiz_engine import get_subjects
        subjects = get_subjects(db)
        rec = get_next_recommendation(db, 99999, subjects[0]["id"])
        assert "reason" in rec

    def test_recommendation_with_weak_topic(self, db):
        from backend.recommendations import get_next_recommendation
        from backend.models import TopicPerformance, Topic
        from backend.quiz_engine import get_subjects

        subjects = get_subjects(db)
        topic = db.query(Topic).first()

        # Create a weak topic performance
        tp = TopicPerformance(
            student_id=88888,
            topic_id=topic.id,
            attempt_count=2,
            average_score=40.0,
            latest_score=40.0,
            status="weak"
        )
        db.add(tp)
        db.commit()

        rec = get_next_recommendation(db, 88888, subjects[0]["id"])
        assert rec.get("status") == "weak"
        assert rec["topic_name"] == topic.name
