"""
Weakness detection module: topic classification, weak concept identification.

Uses a transparent rule-based baseline with ML-ready structure.
"""
import numpy as np
from sqlalchemy.orm import Session
from backend.models import TopicPerformance, Answer, QuizAttempt, Question, Topic


def classify_topic_status(average_score: float, latest_score: float,
                          attempt_count: int) -> str:
    """
    Classify a topic as strong, average, or weak.

    Rules:
    - >= 75% average → strong
    - 50-74% average → average
    - < 50% average → weak

    With nuance:
    - Single attempt with borderline score gets benefit of doubt (one level up)
    - Latest score weighted more if multiple attempts exist
    """
    if attempt_count == 0:
        return "unknown"

    # For single attempt, use the score directly but give slight benefit of doubt
    if attempt_count == 1:
        if average_score >= 75:
            return "strong"
        elif average_score >= 45:
            return "average"
        else:
            return "weak"

    # Weighted score: 60% latest, 40% average (rewards improvement)
    weighted = (latest_score * 0.6) + (average_score * 0.4)

    if weighted >= 75:
        return "strong"
    elif weighted >= 50:
        return "average"
    else:
        return "weak"


def get_student_weaknesses(db: Session, student_id: int, subject_id: int = None) -> dict:
    """
    Analyze student's weaknesses across all topics.

    Returns:
        {
            "strong": [...],
            "average": [...],
            "weak": [...],
            "unknown": [...]
        }
    """
    query = db.query(TopicPerformance).filter(
        TopicPerformance.student_id == student_id
    )

    if subject_id:
        query = query.join(Topic).filter(Topic.subject_id == subject_id)

    performances = query.all()

    result = {"strong": [], "average": [], "weak": [], "unknown": []}

    for tp in performances:
        topic = tp.topic
        entry = {
            "topic_id": tp.topic_id,
            "topic_name": topic.name if topic else f"Topic {tp.topic_id}",
            "average_score": tp.average_score,
            "latest_score": tp.latest_score,
            "attempt_count": tp.attempt_count,
            "status": tp.status
        }

        if tp.status in result:
            result[tp.status].append(entry)
        else:
            result["unknown"].append(entry)

    # Sort weak topics by score ascending (most needy first)
    result["weak"].sort(key=lambda x: x["average_score"])
    result["average"].sort(key=lambda x: x["average_score"])

    return result


def analyze_incorrect_answers(db: Session, student_id: int, topic_id: int) -> dict:
    """
    Analyze the student's incorrect answers for a specific topic.

    Returns:
        {
            "topic_name": str,
            "total_questions": int,
            "incorrect_count": int,
            "score_percentage": float,
            "incorrect_answers": [...],
            "difficulty_breakdown": {...},
            "patterns": [...]
        }
    """
    # Get all answers for this student on this topic
    incorrect = db.query(Answer).join(QuizAttempt).join(
        Question, Answer.question_id == Question.id
    ).filter(
        QuizAttempt.student_id == student_id,
        Question.topic_id == topic_id,
        Answer.correct == False
    ).all()

    total = db.query(Answer).join(QuizAttempt).join(
        Question, Answer.question_id == Question.id
    ).filter(
        QuizAttempt.student_id == student_id,
        Question.topic_id == topic_id
    ).count()

    topic = db.query(Topic).filter(Topic.id == topic_id).first()
    topic_name = topic.name if topic else f"Topic {topic_id}"

    incorrect_details = []
    difficulty_breakdown = {"easy": {"correct": 0, "total": 0},
                           "medium": {"correct": 0, "total": 0},
                           "hard": {"correct": 0, "total": 0}}

    for ans in incorrect:
        q = ans.question
        incorrect_details.append({
            "question_text": q.question_text,
            "student_answer": ans.student_answer,
            "correct_answer": q.correct_answer,
            "difficulty": q.difficulty,
            "explanation": q.explanation
        })

    # Get all answers for difficulty breakdown
    all_answers = db.query(Answer).join(QuizAttempt).join(
        Question, Answer.question_id == Question.id
    ).filter(
        QuizAttempt.student_id == student_id,
        Question.topic_id == topic_id
    ).all()

    for ans in all_answers:
        diff = ans.question.difficulty if ans.question else "medium"
        if diff in difficulty_breakdown:
            difficulty_breakdown[diff]["total"] += 1
            if ans.correct:
                difficulty_breakdown[diff]["correct"] += 1

    # Identify patterns
    patterns = _identify_patterns(incorrect_details)

    score_pct = round(((total - len(incorrect)) / total) * 100, 1) if total > 0 else 0.0

    return {
        "topic_name": topic_name,
        "topic_id": topic_id,
        "total_questions": total,
        "incorrect_count": len(incorrect),
        "score_percentage": score_pct,
        "incorrect_answers": incorrect_details,
        "difficulty_breakdown": difficulty_breakdown,
        "patterns": patterns
    }


def _identify_patterns(incorrect_answers: list) -> list:
    """Identify patterns in incorrect answers (simple text-based analysis)."""
    patterns = []

    if not incorrect_answers:
        return patterns

    # Check difficulty concentration
    diff_counts = {}
    for ans in incorrect_answers:
        d = ans.get("difficulty", "medium")
        diff_counts[d] = diff_counts.get(d, 0) + 1

    if diff_counts.get("easy", 0) > len(incorrect_answers) * 0.5:
        patterns.append("Struggling with basic/foundational concepts")
    if diff_counts.get("hard", 0) > len(incorrect_answers) * 0.5:
        patterns.append("Difficulty with advanced applications")
    if diff_counts.get("medium", 0) > len(incorrect_answers) * 0.6:
        patterns.append("Needs stronger conceptual understanding")

    if len(incorrect_answers) >= 3:
        patterns.append("Multiple errors suggest fundamental concept gaps")

    return patterns


def get_adaptive_difficulty(db: Session, student_id: int, topic_id: int) -> str:
    """
    Determine the appropriate difficulty level for a student on a topic.

    Score < 50% → easy
    50-75% → medium
    > 75% → hard
    """
    tp = db.query(TopicPerformance).filter(
        TopicPerformance.student_id == student_id,
        TopicPerformance.topic_id == topic_id
    ).first()

    if not tp:
        return "easy"

    score = tp.latest_score
    if score < 50:
        return "easy"
    elif score <= 75:
        return "medium"
    else:
        return "hard"


# ============================================================
# ML-READY STRUCTURE
# ============================================================

def extract_features(db: Session, student_id: int, topic_id: int) -> dict:
    """
    Extract features for ML-based weakness classification.
    Can be used to train a model when enough data is available.
    """
    tp = db.query(TopicPerformance).filter(
        TopicPerformance.student_id == student_id,
        TopicPerformance.topic_id == topic_id
    ).first()

    if not tp:
        return None

    analysis = analyze_incorrect_answers(db, student_id, topic_id)
    diff = analysis["difficulty_breakdown"]

    easy_acc = (diff["easy"]["correct"] / diff["easy"]["total"] * 100) if diff["easy"]["total"] > 0 else 0
    med_acc = (diff["medium"]["correct"] / diff["medium"]["total"] * 100) if diff["medium"]["total"] > 0 else 0
    hard_acc = (diff["hard"]["correct"] / diff["hard"]["total"] * 100) if diff["hard"]["total"] > 0 else 0
    error_rate = (analysis["incorrect_count"] / analysis["total_questions"] * 100) if analysis["total_questions"] > 0 else 0

    return {
        "average_score": tp.average_score,
        "latest_score": tp.latest_score,
        "attempt_count": tp.attempt_count,
        "error_rate": error_rate,
        "easy_accuracy": easy_acc,
        "medium_accuracy": med_acc,
        "hard_accuracy": hard_acc,
    }


def ml_classify_weakness(features: dict) -> str:
    """
    ML-based classification placeholder.
    Currently uses the transparent rule-based system.
    When sufficient data (100+ student records) is available,
    this can be replaced with a trained sklearn model.

    Possible models: DecisionTree, LogisticRegression, RandomForest
    Features: average_score, latest_score, attempt_count, error_rate,
              easy_accuracy, medium_accuracy, hard_accuracy
    """
    if not features:
        return "unknown"

    # For now, use the transparent baseline
    return classify_topic_status(
        features["average_score"],
        features["latest_score"],
        features["attempt_count"]
    )
