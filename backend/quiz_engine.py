"""
Quiz engine: question retrieval, quiz creation, answer evaluation, score calculation.
"""
import random
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.models import (Question, QuizAttempt, Answer, Subject, Topic,
                             TopicPerformance)


def get_subjects(db: Session) -> list:
    """Get all available subjects."""
    subjects = db.query(Subject).all()
    return [{"id": s.id, "name": s.name, "description": s.description} for s in subjects]


def get_topics_for_subject(db: Session, subject_id: int) -> list:
    """Get all topics for a given subject."""
    topics = db.query(Topic).filter(Topic.subject_id == subject_id).all()
    return [{"id": t.id, "name": t.name, "description": t.description} for t in topics]


def get_questions(db: Session, subject_id: int, topic_ids: list = None,
                  difficulty: str = None, count: int = 10,
                  exclude_ids: list = None, source: str = None) -> list:
    """Retrieve questions from the bank with optional filters."""
    query = db.query(Question).filter(Question.subject_id == subject_id)

    if topic_ids:
        query = query.filter(Question.topic_id.in_(topic_ids))
    if difficulty:
        query = query.filter(Question.difficulty == difficulty)
    if exclude_ids:
        query = query.filter(Question.id.notin_(exclude_ids))
    if source:
        query = query.filter(Question.source == source)

    questions = query.all()

    # Shuffle and limit
    random.shuffle(questions)
    selected = questions[:count]

    return [{
        "id": q.id,
        "subject_id": q.subject_id,
        "topic_id": q.topic_id,
        "question_text": q.question_text,
        "option_a": q.option_a,
        "option_b": q.option_b,
        "option_c": q.option_c,
        "option_d": q.option_d,
        "correct_answer": q.correct_answer,
        "difficulty": q.difficulty,
        "explanation": q.explanation,
        "topic_name": q.topic.name if q.topic else ""
    } for q in selected]


def get_diagnostic_questions(db: Session, subject_id: int, count: int = 10) -> list:
    """
    Get a balanced diagnostic quiz: sample across topics and difficulties.
    Prefers 'bank' questions for reliable evaluation.
    """
    topics = db.query(Topic).filter(Topic.subject_id == subject_id).all()
    if not topics:
        return []

    # Try to get at least one question per topic
    selected = []
    selected_ids = set()
    per_topic = max(1, count // len(topics))

    for topic in topics:
        topic_qs = db.query(Question).filter(
            Question.topic_id == topic.id,
            Question.source == "bank"
        ).all()
        if not topic_qs:
            topic_qs = db.query(Question).filter(Question.topic_id == topic.id).all()

        random.shuffle(topic_qs)
        for q in topic_qs[:per_topic]:
            if q.id not in selected_ids:
                selected.append(q)
                selected_ids.add(q.id)

    # Fill remaining slots
    remaining = count - len(selected)
    if remaining > 0:
        extra = db.query(Question).filter(
            Question.subject_id == subject_id,
            Question.id.notin_(selected_ids)
        ).all()
        random.shuffle(extra)
        selected.extend(extra[:remaining])

    random.shuffle(selected)
    return [{
        "id": q.id,
        "subject_id": q.subject_id,
        "topic_id": q.topic_id,
        "question_text": q.question_text,
        "option_a": q.option_a,
        "option_b": q.option_b,
        "option_c": q.option_c,
        "option_d": q.option_d,
        "correct_answer": q.correct_answer,
        "difficulty": q.difficulty,
        "explanation": q.explanation,
        "topic_name": q.topic.name if q.topic else ""
    } for q in selected]


def evaluate_quiz(db: Session, student_id: int, subject_id: int,
                  responses: dict, quiz_type: str = "diagnostic") -> dict:
    """
    Evaluate quiz answers and save results.

    Args:
        responses: dict of {question_id: student_answer} e.g. {1: 'A', 2: 'C'}

    Returns:
        dict with score, percentage, topic_scores, details
    """
    if not responses:
        return {"success": False, "message": "No answers submitted."}

    question_ids = [int(qid) for qid in responses.keys()]
    questions = db.query(Question).filter(Question.id.in_(question_ids)).all()
    question_map = {q.id: q for q in questions}

    total = len(question_ids)
    correct_count = 0
    topic_results = {}  # topic_id -> {"correct": n, "total": n, "topic_name": str}
    details = []

    # Create quiz attempt
    attempt = QuizAttempt(
        student_id=student_id,
        subject_id=subject_id,
        quiz_type=quiz_type,
        total_questions=total
    )
    db.add(attempt)
    db.flush()

    for qid, student_ans in responses.items():
        qid = int(qid)
        q = question_map.get(qid)
        if not q:
            continue

        is_correct = (student_ans.upper() == q.correct_answer.upper()) if student_ans else False
        if is_correct:
            correct_count += 1

        # Save answer
        answer = Answer(
            attempt_id=attempt.id,
            question_id=qid,
            student_answer=student_ans.upper() if student_ans else "",
            correct=is_correct
        )
        db.add(answer)

        # Track topic results
        tid = q.topic_id
        if tid not in topic_results:
            topic_results[tid] = {
                "correct": 0, "total": 0,
                "topic_name": q.topic.name if q.topic else f"Topic {tid}",
                "incorrect_questions": []
            }
        topic_results[tid]["total"] += 1
        if is_correct:
            topic_results[tid]["correct"] += 1
        else:
            topic_results[tid]["incorrect_questions"].append({
                "question_id": qid,
                "question_text": q.question_text,
                "student_answer": student_ans,
                "correct_answer": q.correct_answer,
                "explanation": q.explanation
            })

        details.append({
            "question_id": qid,
            "question_text": q.question_text,
            "student_answer": student_ans,
            "correct_answer": q.correct_answer,
            "is_correct": is_correct,
            "topic_name": q.topic.name if q.topic else "",
            "difficulty": q.difficulty
        })

    # Calculate overall score
    percentage = round((correct_count / total) * 100, 1) if total > 0 else 0.0
    attempt.score = correct_count
    attempt.percentage = percentage

    # Calculate topic scores and update topic performance
    topic_scores = {}
    for tid, result in topic_results.items():
        tpct = round((result["correct"] / result["total"]) * 100, 1) if result["total"] > 0 else 0.0
        topic_scores[tid] = {
            "topic_name": result["topic_name"],
            "correct": result["correct"],
            "total": result["total"],
            "percentage": tpct,
            "incorrect_questions": result["incorrect_questions"]
        }

        # Update topic performance
        _update_topic_performance(db, student_id, tid, tpct)

    db.commit()

    return {
        "success": True,
        "attempt_id": attempt.id,
        "score": correct_count,
        "total": total,
        "percentage": percentage,
        "topic_scores": topic_scores,
        "details": details
    }


def _update_topic_performance(db: Session, student_id: int, topic_id: int, new_score: float):
    """Update or create topic performance record."""
    tp = db.query(TopicPerformance).filter(
        TopicPerformance.student_id == student_id,
        TopicPerformance.topic_id == topic_id
    ).first()

    if tp:
        tp.attempt_count += 1
        # Running average
        tp.average_score = round(
            ((tp.average_score * (tp.attempt_count - 1)) + new_score) / tp.attempt_count, 1
        )
        tp.latest_score = new_score
        tp.updated_at = datetime.utcnow()
    else:
        tp = TopicPerformance(
            student_id=student_id,
            topic_id=topic_id,
            attempt_count=1,
            average_score=new_score,
            latest_score=new_score
        )
        db.add(tp)

    # Classify status
    from backend.weakness_detection import classify_topic_status
    tp.status = classify_topic_status(tp.average_score, tp.latest_score, tp.attempt_count)


def get_previously_asked_question_ids(db: Session, student_id: int, topic_id: int) -> list:
    """Get IDs of questions the student has already answered for a topic."""
    results = db.query(Answer.question_id).join(QuizAttempt).join(Question).filter(
        QuizAttempt.student_id == student_id,
        Question.topic_id == topic_id
    ).all()
    return [r[0] for r in results]


def add_ai_questions_to_db(db: Session, questions_data: list, subject_id: int) -> list:
    """Add AI-generated questions to the database."""
    added = []
    for qd in questions_data:
        # Validate
        if not qd.get("question") or not qd.get("options") or not qd.get("correct_answer"):
            continue
        options = qd["options"]
        if len(options) != 4:
            continue

        # Find topic
        topic = db.query(Topic).filter(
            Topic.subject_id == subject_id,
            Topic.name == qd.get("topic", "")
        ).first()
        if not topic:
            continue

        correct = qd["correct_answer"].strip()
        # Map correct answer to option letter
        correct_letter = None
        for i, opt in enumerate(options):
            if opt.strip() == correct.strip():
                correct_letter = chr(65 + i)  # A, B, C, D
                break

        if not correct_letter:
            # Try if it's already a letter
            if correct.upper() in ["A", "B", "C", "D"]:
                correct_letter = correct.upper()
            else:
                continue

        q = Question(
            subject_id=subject_id,
            topic_id=topic.id,
            question_text=qd["question"],
            question_type="mcq",
            option_a=options[0],
            option_b=options[1],
            option_c=options[2],
            option_d=options[3],
            correct_answer=correct_letter,
            difficulty=qd.get("difficulty", "medium"),
            explanation=qd.get("explanation", ""),
            source="ai_generated"
        )
        db.add(q)
        added.append(q)

    if added:
        db.commit()
    return added
