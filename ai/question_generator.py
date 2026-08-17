"""
AI-powered question generator using Gemini.
"""
from ai.gemini_client import generate_json, is_gemini_available
from ai.prompts import question_generation_prompt


def generate_practice_questions(subject: str, topic: str, weak_concepts: list,
                                 difficulty: str = "medium", count: int = 5,
                                 rag_context: str = "",
                                 language: str = "English") -> dict:
    """
    Generate targeted practice questions using Gemini.

    Returns:
        {"success": True, "questions": [validated_questions]}
        or
        {"success": False, "error": "..."}
    """
    if not is_gemini_available():
        return {"success": False, "error": "AI question generation unavailable."}

    prompt = question_generation_prompt(
        subject=subject,
        topic=topic,
        weak_concepts=weak_concepts,
        difficulty=difficulty,
        count=count,
        rag_context=rag_context,
        language=language
    )

    result = generate_json(prompt)
    if not result["success"]:
        return result

    data = result["data"]

    # Extract questions list
    questions = data if isinstance(data, list) else data.get("questions", [])

    # Validate each question
    validated = []
    for q in questions:
        valid = _validate_question(q, topic, difficulty)
        if valid:
            validated.append(valid)

    if not validated:
        return {"success": False, "error": "AI generated questions did not pass validation."}

    return {"success": True, "questions": validated}


def _validate_question(q: dict, expected_topic: str, expected_difficulty: str) -> dict:
    """
    Validate a generated question meets requirements.

    Requirements:
    - Has question text
    - Exactly 4 options
    - One correct answer matching an option
    - No duplicate options
    - Valid difficulty
    """
    if not q.get("question"):
        return None

    options = q.get("options", [])
    if not isinstance(options, list) or len(options) != 4:
        return None

    # Remove empty options
    options = [str(o).strip() for o in options if str(o).strip()]
    if len(options) != 4:
        return None

    # Check for duplicates
    if len(set(options)) != 4:
        return None

    correct = q.get("correct_answer", "").strip()
    if not correct:
        return None

    # Ensure correct answer matches an option
    if correct not in options:
        # Try fuzzy match
        match = None
        for opt in options:
            if correct.lower() == opt.lower():
                match = opt
                break
        if match:
            correct = match
        else:
            return None

    # Validate difficulty
    difficulty = q.get("difficulty", expected_difficulty).lower()
    if difficulty not in ["easy", "medium", "hard"]:
        difficulty = expected_difficulty

    return {
        "question": q["question"],
        "options": options,
        "correct_answer": correct,
        "explanation": q.get("explanation", ""),
        "topic": q.get("topic", expected_topic),
        "difficulty": difficulty
    }
