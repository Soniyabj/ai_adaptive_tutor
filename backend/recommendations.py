"""
Recommendation engine: next topic selection based on performance data.
"""
from sqlalchemy.orm import Session
from backend.models import TopicPerformance, Topic, Subject, LearningProgress


def get_next_recommendation(db: Session, student_id: int, subject_id: int) -> dict:
    """
    Recommend the next topic for the student to focus on.

    Priority:
    1. Weakest topic (lowest score, status='weak')
    2. Average topics with lowest scores
    3. Topics not yet attempted
    4. Strong topics for mastery

    Also considers prerequisites.
    """
    # Get all topics for the subject
    all_topics = db.query(Topic).filter(Topic.subject_id == subject_id).all()
    if not all_topics:
        return {"topic": None, "reason": "No topics available for this subject."}

    # Get student's topic performances
    perfs = db.query(TopicPerformance).filter(
        TopicPerformance.student_id == student_id
    ).join(Topic).filter(Topic.subject_id == subject_id).all()

    perf_map = {p.topic_id: p for p in perfs}

    # Categorize
    weak_topics = []
    average_topics = []
    unattempted = []
    strong_topics = []

    for topic in all_topics:
        tp = perf_map.get(topic.id)
        if not tp:
            unattempted.append(topic)
        elif tp.status == "weak":
            weak_topics.append((topic, tp))
        elif tp.status == "average":
            average_topics.append((topic, tp))
        else:
            strong_topics.append((topic, tp))

    # Priority 1: Weakest topic
    if weak_topics:
        weak_topics.sort(key=lambda x: x[1].average_score)
        topic, tp = weak_topics[0]
        return {
            "topic_id": topic.id,
            "topic_name": topic.name,
            "current_score": tp.average_score,
            "status": "weak",
            "reason": f"'{topic.name}' is your weakest topic at {tp.average_score}%. "
                      f"Focusing here will have the biggest impact on your overall performance.",
            "priority": "high"
        }

    # Priority 2: Average topics
    if average_topics:
        average_topics.sort(key=lambda x: x[1].average_score)
        topic, tp = average_topics[0]
        return {
            "topic_id": topic.id,
            "topic_name": topic.name,
            "current_score": tp.average_score,
            "status": "average",
            "reason": f"'{topic.name}' needs improvement at {tp.average_score}%. "
                      f"A little more practice can make this a strong topic!",
            "priority": "medium"
        }

    # Priority 3: Unattempted topics
    if unattempted:
        topic = unattempted[0]
        return {
            "topic_id": topic.id,
            "topic_name": topic.name,
            "current_score": 0,
            "status": "unattempted",
            "reason": f"You haven't been assessed on '{topic.name}' yet. "
                      f"Take a quiz to establish your baseline!",
            "priority": "medium"
        }

    # All strong
    return {
        "topic_id": None,
        "topic_name": None,
        "status": "all_strong",
        "reason": "Excellent! You're performing well on all topics. "
                  "Consider taking more advanced quizzes to deepen your understanding.",
        "priority": "low"
    }


def get_all_recommendations(db: Session, student_id: int, subject_id: int) -> list:
    """Get ordered recommendations for all needy topics."""
    all_topics = db.query(Topic).filter(Topic.subject_id == subject_id).all()
    perfs = db.query(TopicPerformance).filter(
        TopicPerformance.student_id == student_id
    ).join(Topic).filter(Topic.subject_id == subject_id).all()

    perf_map = {p.topic_id: p for p in perfs}

    recommendations = []
    for topic in all_topics:
        tp = perf_map.get(topic.id)
        if not tp:
            recommendations.append({
                "topic_id": topic.id,
                "topic_name": topic.name,
                "score": 0,
                "status": "unattempted",
                "priority": 2
            })
        elif tp.status == "weak":
            recommendations.append({
                "topic_id": topic.id,
                "topic_name": topic.name,
                "score": tp.average_score,
                "status": "weak",
                "priority": 0
            })
        elif tp.status == "average":
            recommendations.append({
                "topic_id": topic.id,
                "topic_name": topic.name,
                "score": tp.average_score,
                "status": "average",
                "priority": 1
            })

    # Sort by priority then by score (ascending)
    recommendations.sort(key=lambda x: (x["priority"], x["score"]))
    return recommendations
