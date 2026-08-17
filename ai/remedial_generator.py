"""
Remedial content generator using Gemini.
"""
from ai.gemini_client import generate_content, generate_json, is_gemini_available
from ai.prompts import remedial_learning_prompt, weak_concept_analysis_prompt


def generate_remedial_content(subject: str, topic: str, weak_concepts: list,
                               score: float, incorrect_answers: list = None,
                               rag_context: str = "",
                               language: str = "English") -> dict:
    """
    Generate personalized remedial learning material.

    Returns:
        {"success": True, "content": "formatted remedial material"}
        or
        {"success": False, "error": "error message"}
    """
    if not is_gemini_available():
        return _fallback_remedial(topic, weak_concepts, score)

    prompt = remedial_learning_prompt(
        subject=subject,
        topic=topic,
        weak_concepts=weak_concepts,
        score=score,
        incorrect_answers=incorrect_answers or [],
        rag_context=rag_context,
        language=language
    )

    result = generate_content(prompt)
    return result


def analyze_weak_concepts(topic: str, incorrect_answers: list,
                          score: float) -> dict:
    """
    Analyze incorrect answers to identify specific weak concepts.

    Returns:
        {"success": True, "data": {"topic": ..., "weak_concepts": [...], ...}}
        or
        {"success": False, "error": "..."}
    """
    if not is_gemini_available():
        return _fallback_concept_analysis(topic, incorrect_answers, score)

    if not incorrect_answers:
        return {
            "success": True,
            "data": {
                "topic": topic,
                "weak_concepts": [f"General {topic} concepts"],
                "reason": "No specific incorrect answers to analyze.",
                "severity": "low"
            }
        }

    prompt = weak_concept_analysis_prompt(topic, incorrect_answers, score)
    result = generate_json(prompt)

    if result["success"]:
        data = result["data"]
        # Validate structure
        if "weak_concepts" not in data:
            data["weak_concepts"] = [f"General {topic} concepts"]
        if "topic" not in data:
            data["topic"] = topic
        if "reason" not in data:
            data["reason"] = "Analysis based on incorrect answer patterns."
        return {"success": True, "data": data}

    return result


def _fallback_remedial(topic: str, weak_concepts: list, score: float) -> dict:
    """Fallback when Gemini is unavailable."""
    concepts = ", ".join(weak_concepts) if weak_concepts else topic
    content = f"""## Remedial Learning: {topic}

**AI features are temporarily unavailable.** Basic learning guidance is provided below.

### Focus Areas
Your current score on {topic} is {score}%. The following concepts need attention:
- {concepts}

### Study Recommendations
1. Review your course material and notes on {topic}
2. Focus specifically on: {concepts}
3. Practice problems starting with easy difficulty
4. Re-take the quiz after studying to measure improvement

### Tips
- Start with basic definitions and build up
- Try to explain the concepts in your own words
- Work through examples step by step
- Upload your study material for AI-powered help when available"""

    return {"success": True, "content": content}


def _fallback_concept_analysis(topic: str, incorrect_answers: list, score: float) -> dict:
    """Fallback concept analysis without Gemini."""
    return {
        "success": True,
        "data": {
            "topic": topic,
            "weak_concepts": [f"General {topic} concepts"],
            "reason": f"Score of {score}% indicates need for review. AI analysis unavailable for detailed concept identification.",
            "severity": "medium" if score >= 30 else "high"
        }
    }
