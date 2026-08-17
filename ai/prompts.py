"""
Prompt templates for all Gemini interactions.
"""


def remedial_learning_prompt(subject: str, topic: str, weak_concepts: list,
                              score: float, incorrect_answers: list,
                              rag_context: str = "", language: str = "English") -> str:
    """Generate prompt for personalized remedial learning material."""
    concepts_str = ", ".join(weak_concepts) if weak_concepts else topic
    mistakes_str = ""
    if incorrect_answers:
        for i, ans in enumerate(incorrect_answers[:5], 1):
            mistakes_str += f"\n  {i}. Q: {ans.get('question_text', '')[:100]}"
            mistakes_str += f"\n     Student answered: {ans.get('student_answer', '')}"
            mistakes_str += f"\n     Correct answer: {ans.get('correct_answer', '')}"

    # Determine complexity level
    if score < 50:
        level = "beginner"
        level_instruction = "Use simple language, basic examples, and step-by-step explanations. Assume minimal prior knowledge."
    elif score <= 75:
        level = "intermediate"
        level_instruction = "Use moderate technical language, practical examples, and build on basic understanding."
    else:
        level = "advanced"
        level_instruction = "Use technical language, advanced applications, and focus on deeper understanding and edge cases."

    rag_instruction = ""
    if rag_context:
        rag_instruction = f"""
STUDY MATERIAL CONTEXT:
Use the following content from the student's uploaded study material as the primary reference:
---
{rag_context}
---
Do not claim information came from the uploaded material if it was not present in the context above.
If the material does not contain enough information, clearly state that and supplement with general knowledge."""

    return f"""You are a personalized AI tutor. Generate remedial learning material in {language}.

STUDENT PROFILE:
- Subject: {subject}
- Topic: {topic}
- Weak Concepts: {concepts_str}
- Current Score: {score}%
- Level: {level}
- Previous Mistakes: {mistakes_str if mistakes_str else "None provided"}
{rag_instruction}

INSTRUCTIONS:
{level_instruction}

Generate the following sections:

1. **Simple Explanation**: Clear, {level}-friendly explanation of {concepts_str}
2. **Example**: A practical, easy-to-understand example
3. **Key Points**: 5-7 important points to remember
4. **Common Mistakes**: 3-4 mistakes students commonly make with these concepts
5. **Quick Practice**: 2-3 short questions for self-check (with answers)
6. **Revision Plan**: A brief study plan for mastering this topic

Keep the tone supportive and encouraging. Never shame the student for their score.
Respond in {language}."""


def weak_concept_analysis_prompt(topic: str, incorrect_answers: list,
                                  score: float) -> str:
    """Generate prompt for analyzing weak concepts from incorrect answers."""
    mistakes = ""
    for i, ans in enumerate(incorrect_answers[:8], 1):
        mistakes += f"\n{i}. Question: {ans.get('question_text', '')}"
        mistakes += f"\n   Student Answer: {ans.get('student_answer', '')}"
        mistakes += f"\n   Correct Answer: {ans.get('correct_answer', '')}"
        if ans.get('explanation'):
            mistakes += f"\n   Explanation: {ans.get('explanation', '')}"

    return f"""Analyze the following incorrect answers for the topic "{topic}" and identify the specific weak concepts.

Topic: {topic}
Score: {score}%

Incorrect Answers:
{mistakes}

Respond ONLY in this exact JSON format:
{{
  "topic": "{topic}",
  "weak_concepts": ["concept1", "concept2", "concept3"],
  "reason": "Brief explanation of why these concepts are weak based on the error patterns",
  "severity": "high/medium/low"
}}

Be specific about the sub-concepts. For example, for "Random Forest", weak concepts could be "Ensemble Learning", "Bagging vs Boosting", "Feature Importance", etc."""


def direct_mode_prompt(question: str, subject: str, topic: str,
                        rag_context: str = "", language: str = "English") -> str:
    """Generate prompt for direct answer mode."""
    rag_instruction = ""
    if rag_context:
        rag_instruction = f"""
STUDY MATERIAL CONTEXT:
Use this content from the student's uploaded study material as primary reference:
---
{rag_context}
---
Do not claim information came from the uploaded material if it was not present above."""

    return f"""You are a helpful AI tutor. Answer the student's question clearly in {language}.

Subject: {subject}
Topic: {topic}
{rag_instruction}

Student's Question: {question}

Provide:
1. **Clear Explanation**: Direct, clear answer
2. **Example**: A practical example to illustrate
3. **Key Takeaway**: Main point to remember

Keep it concise and educational. Respond in {language}."""


def guided_hint_prompt(question: str, topic: str, hint_number: int,
                        previous_attempts: list = None,
                        rag_context: str = "", language: str = "English") -> str:
    """Generate prompt for guided learning hints."""
    attempts_str = ""
    if previous_attempts:
        for i, att in enumerate(previous_attempts, 1):
            attempts_str += f"\nAttempt {i}: {att.get('response', '')}"
            if att.get('evaluation'):
                attempts_str += f"\nFeedback: {att.get('evaluation', '')}"

    rag_instruction = ""
    if rag_context:
        rag_instruction = f"""
REFERENCE MATERIAL:
---
{rag_context}
---"""

    if hint_number == 1:
        hint_instruction = """Give a CONCEPTUAL hint that guides the student toward understanding.
Do NOT reveal the answer. Ask the student to think about a specific aspect of the concept.
End with a guiding question to encourage the student to attempt an answer."""
    elif hint_number == 2:
        hint_instruction = """Give a STRONGER hint with more specific guidance.
Point out what was correct in their previous attempt and what needs more thought.
Provide a partial framework or structure they can build on.
Still do NOT give the complete answer."""
    elif hint_number >= 3:
        hint_instruction = """The student has been struggling. Provide:
1. Acknowledge their effort positively
2. Break down the concept step by step
3. Give the complete explanation and answer
4. Highlight the key insight they were missing"""

    return f"""You are a guided AI tutor. Your role is to help the student understand, NOT just give answers.

RULES:
1. Never shame the student
2. Be supportive and encouraging
3. Adapt to their level of understanding
4. Focus on building reasoning skills

Topic: {topic}
Student's Question: {question}
Hint Number: {hint_number}
{rag_instruction}

Previous Attempts: {attempts_str if attempts_str else "No previous attempts"}

INSTRUCTION: {hint_instruction}

Respond in {language}."""


def evaluate_attempt_prompt(question: str, topic: str, student_response: str,
                             language: str = "English") -> str:
    """Generate prompt for evaluating a student's attempt."""
    return f"""Evaluate the student's attempt at answering a question. Respond in {language}.

Topic: {topic}
Question: {question}
Student's Response: {student_response}

Respond in this JSON format:
{{
  "is_correct": true/false,
  "correctness_level": "correct/partially_correct/incorrect",
  "feedback": "Detailed feedback on what's right and what needs improvement",
  "correct_parts": ["list of concepts the student got right"],
  "missing_parts": ["list of concepts or details that are missing or wrong"]
}}

Be encouraging and constructive. Identify specific strengths in the student's response."""


def question_generation_prompt(subject: str, topic: str, weak_concepts: list,
                                difficulty: str, count: int,
                                rag_context: str = "",
                                language: str = "English") -> str:
    """Generate prompt for AI question generation."""
    concepts_str = ", ".join(weak_concepts) if weak_concepts else topic

    rag_instruction = ""
    if rag_context:
        rag_instruction = f"""
BASE QUESTIONS ON THIS STUDY MATERIAL:
---
{rag_context}
---"""

    return f"""Generate {count} multiple-choice questions for practice in {language}.

Subject: {subject}
Topic: {topic}
Focus Concepts: {concepts_str}
Difficulty: {difficulty}
{rag_instruction}

REQUIREMENTS:
- Each question must have exactly 4 options
- Exactly one correct answer per question
- No duplicate options
- Options should be plausible (not obviously wrong)
- Questions should test understanding, not just memorization
- Target the specified weak concepts

Respond ONLY in this exact JSON format:
{{
  "questions": [
    {{
      "question": "Question text here?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_answer": "The correct option text (must match one option exactly)",
      "explanation": "Why this is correct",
      "topic": "{topic}",
      "difficulty": "{difficulty}"
    }}
  ]
}}

Generate exactly {count} questions."""


def personalized_feedback_prompt(topic: str, before_score: float,
                                  after_score: float, improvement: float,
                                  language: str = "English") -> str:
    """Generate prompt for personalized improvement feedback."""
    return f"""Generate brief, personalized feedback for a student in {language}.

Topic: {topic}
Before Score: {before_score}%
After Score: {after_score}%
Improvement: {'+' if improvement >= 0 else ''}{improvement} percentage points

Provide:
1. Acknowledgment of their effort
2. Specific praise for improvement (or encouragement if no improvement)
3. One actionable tip for further improvement
4. Motivational closing

Keep it brief (3-5 sentences). Be genuinely encouraging. Respond in {language}."""


def next_topic_recommendation_prompt(current_topic: str, performance_data: list,
                                      language: str = "English") -> str:
    """Generate prompt for natural-language recommendation."""
    perf_str = ""
    for p in performance_data:
        perf_str += f"\n- {p['topic_name']}: {p.get('average_score', 0)}% ({p.get('status', 'unknown')})"

    return f"""Based on the student's performance, provide a personalized recommendation in {language}.

Current topic completed: {current_topic}

All topic performances:
{perf_str}

Provide:
1. A brief congratulation for completing {current_topic}
2. What to focus on next and why
3. How the topics connect to each other
4. A brief study strategy

Keep it concise and motivational. Respond in {language}."""
