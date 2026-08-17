"""
Guided AI Tutor: implements the "Don't Give Me the Answer" tutoring system.
"""
from ai.gemini_client import generate_content, generate_json, is_gemini_available
from ai.prompts import guided_hint_prompt, evaluate_attempt_prompt, direct_mode_prompt


def get_direct_answer(question: str, subject: str, topic: str,
                      rag_context: str = "", language: str = "English") -> dict:
    """
    Direct mode: Provide full explanation with answer.

    Returns:
        {"success": True, "content": "response"}
    """
    if not is_gemini_available():
        return {"success": False, "error": "AI features are temporarily unavailable. Please try again later."}

    prompt = direct_mode_prompt(question, subject, topic, rag_context, language)
    return generate_content(prompt)


def get_guided_hint(question: str, topic: str, hint_number: int,
                    previous_attempts: list = None,
                    rag_context: str = "", language: str = "English") -> dict:
    """
    Guided mode: Generate a progressive hint.

    Args:
        hint_number: 1 = conceptual hint, 2 = stronger hint, 3+ = full explanation
        previous_attempts: list of {"response": str, "evaluation": str}

    Returns:
        {"success": True, "content": "hint text", "is_final": bool}
    """
    if not is_gemini_available():
        return {"success": False, "error": "AI features are temporarily unavailable."}

    prompt = guided_hint_prompt(
        question=question,
        topic=topic,
        hint_number=hint_number,
        previous_attempts=previous_attempts,
        rag_context=rag_context,
        language=language
    )

    result = generate_content(prompt)
    if result["success"]:
        result["is_final"] = hint_number >= 3
    return result


def evaluate_student_attempt(question: str, topic: str,
                              student_response: str,
                              language: str = "English") -> dict:
    """
    Evaluate a student's attempt at answering a question.

    Returns:
        {"success": True, "data": {"is_correct": bool, "feedback": str, ...}}
    """
    if not is_gemini_available():
        return {
            "success": False,
            "error": "AI evaluation unavailable. Please try again later."
        }

    if not student_response or not student_response.strip():
        return {
            "success": True,
            "data": {
                "is_correct": False,
                "correctness_level": "incorrect",
                "feedback": "Please provide your attempt before requesting evaluation.",
                "correct_parts": [],
                "missing_parts": ["No response provided"]
            }
        }

    prompt = evaluate_attempt_prompt(question, topic, student_response, language)
    result = generate_json(prompt)

    if result["success"]:
        data = result["data"]
        # Ensure required fields
        if "is_correct" not in data:
            data["is_correct"] = False
        if "feedback" not in data:
            data["feedback"] = "Could not evaluate. Please try again."
        if "correctness_level" not in data:
            data["correctness_level"] = "correct" if data["is_correct"] else "incorrect"
        return {"success": True, "data": data}

    # If JSON parsing failed, return the raw content as feedback
    if "raw" in result:
        return {
            "success": True,
            "data": {
                "is_correct": False,
                "correctness_level": "unknown",
                "feedback": result["raw"],
                "correct_parts": [],
                "missing_parts": []
            }
        }

    return result


class GuidedSession:
    """
    Manages state for a guided tutoring session.
    """

    def __init__(self, question: str, topic: str, subject: str = "",
                 rag_context: str = "", language: str = "English"):
        self.question = question
        self.topic = topic
        self.subject = subject
        self.rag_context = rag_context
        self.language = language
        self.hint_number = 0
        self.attempts = []  # List of {"response": str, "evaluation": str}
        self.final_revealed = False
        self.current_hint = ""

    def get_next_hint(self) -> dict:
        """Get the next hint in the progression."""
        self.hint_number += 1
        result = get_guided_hint(
            question=self.question,
            topic=self.topic,
            hint_number=self.hint_number,
            previous_attempts=self.attempts,
            rag_context=self.rag_context,
            language=self.language
        )

        if result["success"]:
            self.current_hint = result["content"]
            if result.get("is_final"):
                self.final_revealed = True

        return result

    def submit_attempt(self, response: str) -> dict:
        """Submit a student attempt and get evaluation."""
        eval_result = evaluate_student_attempt(
            question=self.question,
            topic=self.topic,
            student_response=response,
            language=self.language
        )

        if eval_result["success"]:
            self.attempts.append({
                "response": response,
                "evaluation": eval_result["data"].get("feedback", "")
            })

            if eval_result["data"].get("is_correct"):
                self.final_revealed = True

        return eval_result

    def to_dict(self) -> dict:
        """Serialize session state for storage."""
        return {
            "question": self.question,
            "topic": self.topic,
            "subject": self.subject,
            "rag_context": self.rag_context,
            "language": self.language,
            "hint_number": self.hint_number,
            "attempts": self.attempts,
            "final_revealed": self.final_revealed,
            "current_hint": self.current_hint
        }

    @classmethod
    def from_dict(cls, data: dict) -> "GuidedSession":
        """Deserialize session state."""
        session = cls(
            question=data["question"],
            topic=data["topic"],
            subject=data.get("subject", ""),
            rag_context=data.get("rag_context", ""),
            language=data.get("language", "English")
        )
        session.hint_number = data.get("hint_number", 0)
        session.attempts = data.get("attempts", [])
        session.final_revealed = data.get("final_revealed", False)
        session.current_hint = data.get("current_hint", "")
        return session
