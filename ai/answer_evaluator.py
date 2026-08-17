"""
Answer evaluator using Gemini for free-text answer evaluation.
"""
from ai.gemini_client import generate_json, is_gemini_available
from ai.prompts import evaluate_attempt_prompt, personalized_feedback_prompt
from ai.gemini_client import generate_content


def evaluate_free_text_answer(question: str, topic: str,
                               student_response: str,
                               language: str = "English") -> dict:
    """Evaluate a free-text answer using Gemini."""
    if not is_gemini_available():
        return {"success": False, "error": "AI evaluation unavailable."}

    prompt = evaluate_attempt_prompt(question, topic, student_response, language)
    return generate_json(prompt)


def generate_improvement_feedback(topic: str, before_score: float,
                                   after_score: float, improvement: float,
                                   language: str = "English") -> dict:
    """Generate personalized feedback on improvement."""
    if not is_gemini_available():
        return _fallback_feedback(topic, before_score, after_score, improvement)

    prompt = personalized_feedback_prompt(topic, before_score, after_score,
                                          improvement, language)
    return generate_content(prompt)


def _fallback_feedback(topic: str, before: float, after: float,
                        improvement: float) -> dict:
    """Fallback feedback without Gemini."""
    if improvement > 20:
        msg = f"Outstanding improvement on {topic}! You went from {before}% to {after}% — that's a {improvement} point gain! Keep up this momentum."
    elif improvement > 0:
        msg = f"Good progress on {topic}! You improved from {before}% to {after}%. Keep practicing to strengthen your understanding further."
    elif improvement == 0:
        msg = f"Your score on {topic} stayed at {after}%. Try reviewing the material again and focusing on the specific concepts you found challenging."
    else:
        msg = f"Don't worry about the dip on {topic}. Learning isn't always linear. Review the concepts you found difficult and try again — you've got this!"

    return {"success": True, "content": msg}
