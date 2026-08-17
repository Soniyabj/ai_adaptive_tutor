"""
Performance tracking and statistics module.
"""
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.models import (TopicPerformance, QuizAttempt, Answer, Question,
                             Topic, Subject, LearningProgress)


def get_overall_stats(db: Session, student_id: int) -> dict:
    """Get overall performance statistics for a student."""
    attempts = db.query(QuizAttempt).filter(
        QuizAttempt.student_id == student_id
    ).all()

    if not attempts:
        return {
            "total_quizzes": 0,
            "average_score": 0.0,
            "strong_count": 0,
            "average_count": 0,
            "weak_count": 0,
            "total_improvement": 0.0,
            "total_questions_answered": 0
        }

    total_quizzes = len(attempts)
    avg_score = round(sum(a.percentage for a in attempts) / total_quizzes, 1)
    total_questions = sum(a.total_questions for a in attempts)

    # Count topic statuses
    perfs = db.query(TopicPerformance).filter(
        TopicPerformance.student_id == student_id
    ).all()

    strong = sum(1 for p in perfs if p.status == "strong")
    average = sum(1 for p in perfs if p.status == "average")
    weak = sum(1 for p in perfs if p.status == "weak")

    # Calculate total improvement
    progress = db.query(LearningProgress).filter(
        LearningProgress.student_id == student_id,
        LearningProgress.improvement > 0
    ).all()
    total_improvement = round(sum(p.improvement for p in progress), 1) if progress else 0.0

    return {
        "total_quizzes": total_quizzes,
        "average_score": avg_score,
        "strong_count": strong,
        "average_count": average,
        "weak_count": weak,
        "total_improvement": total_improvement,
        "total_questions_answered": total_questions
    }


def get_topic_performance_data(db: Session, student_id: int, subject_id: int = None) -> list:
    """Get topic performance data for charts."""
    query = db.query(TopicPerformance).filter(
        TopicPerformance.student_id == student_id
    )
    if subject_id:
        query = query.join(Topic).filter(Topic.subject_id == subject_id)

    perfs = query.all()

    return [{
        "topic_id": p.topic_id,
        "topic_name": p.topic.name if p.topic else f"Topic {p.topic_id}",
        "average_score": p.average_score,
        "latest_score": p.latest_score,
        "attempt_count": p.attempt_count,
        "status": p.status
    } for p in perfs]


def get_quiz_history(db: Session, student_id: int, limit: int = 20) -> list:
    """Get recent quiz history."""
    attempts = db.query(QuizAttempt).filter(
        QuizAttempt.student_id == student_id
    ).order_by(QuizAttempt.created_at.desc()).limit(limit).all()

    return [{
        "id": a.id,
        "subject": a.subject.name if a.subject else "",
        "quiz_type": a.quiz_type,
        "score": a.score,
        "total_questions": a.total_questions,
        "percentage": a.percentage,
        "created_at": a.created_at.strftime("%Y-%m-%d %H:%M") if a.created_at else ""
    } for a in attempts]


def get_topic_progress_over_time(db: Session, student_id: int, topic_id: int) -> list:
    """Get score progression for a specific topic over multiple attempts."""
    # Manual calculation — SQLite boolean sum can be unreliable
    attempts_data = db.query(QuizAttempt).join(Answer).join(
        Question, Answer.question_id == Question.id
    ).filter(
        QuizAttempt.student_id == student_id,
        Question.topic_id == topic_id
    ).distinct().order_by(QuizAttempt.created_at).all()

    progress = []
    for attempt in attempts_data:
        topic_answers = [a for a in attempt.answers if a.question and a.question.topic_id == topic_id]
        if not topic_answers:
            continue
        correct = sum(1 for a in topic_answers if a.correct)
        total = len(topic_answers)
        pct = round((correct / total) * 100, 1) if total > 0 else 0
        progress.append({
            "attempt_id": attempt.id,
            "date": attempt.created_at.strftime("%Y-%m-%d %H:%M") if attempt.created_at else "",
            "quiz_type": attempt.quiz_type,
            "correct": correct,
            "total": total,
            "percentage": pct
        })

    return progress


def get_improvement_data(db: Session, student_id: int) -> list:
    """Get before/after improvement data for all topics."""
    progress = db.query(LearningProgress).filter(
        LearningProgress.student_id == student_id
    ).all()

    return [{
        "topic_id": p.topic_id,
        "topic_name": p.topic.name if p.topic else f"Topic {p.topic_id}",
        "before_score": p.before_score,
        "after_score": p.after_score,
        "improvement": p.improvement,
        "completed": p.completed
    } for p in progress]


def record_learning_progress(db: Session, student_id: int, topic_id: int,
                              before_score: float, after_score: float) -> dict:
    """Record or update learning progress for before/after comparison."""
    progress = db.query(LearningProgress).filter(
        LearningProgress.student_id == student_id,
        LearningProgress.topic_id == topic_id
    ).first()

    improvement = round(after_score - before_score, 1)

    if progress:
        # Keep the original before_score, update the after
        if progress.before_score > 0:
            progress.after_score = after_score
            progress.improvement = round(after_score - progress.before_score, 1)
        else:
            progress.before_score = before_score
            progress.after_score = after_score
            progress.improvement = improvement
        progress.completed = after_score >= 75
    else:
        progress = LearningProgress(
            student_id=student_id,
            topic_id=topic_id,
            before_score=before_score,
            after_score=after_score,
            improvement=improvement,
            completed=after_score >= 75
        )
        db.add(progress)

    db.commit()

    return {
        "before": progress.before_score,
        "after": progress.after_score,
        "improvement": progress.improvement,
        "completed": progress.completed
    }
