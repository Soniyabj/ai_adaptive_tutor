"""
Practice page: targeted practice questions + re-test with before/after comparison.
"""
import streamlit as st
from backend.database import get_session
from backend.models import Subject, Topic, TopicPerformance
from backend.quiz_engine import (get_questions, evaluate_quiz,
                                  add_ai_questions_to_db,
                                  get_previously_asked_question_ids)
from backend.weakness_detection import (analyze_incorrect_answers,
                                         get_adaptive_difficulty)
from backend.performance import record_learning_progress
from ai.question_generator import generate_practice_questions
from ai.gemini_client import is_gemini_available
from rag.retriever import retrieve_context
from utils.helpers import require_auth


def show_practice():
    user = require_auth()
    db = get_session()
    try:
        practice_mode = st.session_state.get("practice_mode", "practice")
        is_retest = practice_mode == "retest"

        title = "🔄 Re-Test" if is_retest else "💪 Targeted Practice"
        subtitle = ("Test your knowledge after learning to measure improvement"
                    if is_retest else
                    "Reinforce weak concepts with targeted questions")

        st.markdown(f'<div class="main-header"><h1>{title}</h1><p>{subtitle}</p></div>',
                    unsafe_allow_html=True)

        # Initialize practice state
        if "practice_state" not in st.session_state:
            st.session_state.practice_state = "setup"
        if "practice_questions" not in st.session_state:
            st.session_state.practice_questions = []
        if "practice_responses" not in st.session_state:
            st.session_state.practice_responses = {}
        if "practice_results" not in st.session_state:
            st.session_state.practice_results = None

        if st.session_state.practice_state == "setup":
            _show_practice_setup(user, db, is_retest)
        elif st.session_state.practice_state == "taking":
            _show_practice_taking(user, db, is_retest)
        elif st.session_state.practice_state == "results":
            _show_practice_results(user, db, is_retest)

    finally:
        db.close()


def _show_practice_setup(user, db, is_retest):
    """Practice/Retest setup."""
    subjects = db.query(Subject).all()
    if not subjects:
        st.warning("No subjects available.")
        return
    subject = subjects[0]

    topics = db.query(Topic).filter(Topic.subject_id == subject.id).all()
    topic_names = [t.name for t in topics]

    prefill_name = st.session_state.get("practice_topic_name") or st.session_state.get("retest_topic_name", "")
    default_idx = topic_names.index(prefill_name) if prefill_name in topic_names else 0

    col1, col2, col3 = st.columns(3)
    with col1:
        selected_topic_name = st.selectbox("Select Topic", topic_names, index=default_idx)
    with col2:
        num_questions = st.slider("Number of Questions", 3, 15, 8)
    with col3:
        language = st.selectbox("Language", ["English", "Hindi", "Kannada"])

    selected_topic = next((t for t in topics if t.name == selected_topic_name), None)
    if not selected_topic:
        return

    # Get adaptive difficulty
    adaptive_diff = get_adaptive_difficulty(db, user["id"], selected_topic.id)
    tp = db.query(TopicPerformance).filter(
        TopicPerformance.student_id == user["id"],
        TopicPerformance.topic_id == selected_topic.id
    ).first()

    current_score = tp.latest_score if tp else 0.0

    # Info card
    st.markdown(f"""
    <div style="background:white;border-radius:16px;padding:1.5rem;
                box-shadow:0 4px 16px rgba(0,0,0,0.08);margin:1rem 0">
        <h4 style="margin:0">📊 {selected_topic_name} — Current Score: {current_score:.0f}%</h4>
        <p style="color:#6B7280;margin:0.5rem 0 0 0">
            Adaptive Difficulty: <strong>{adaptive_diff.title()}</strong> &nbsp;|&nbsp;
            {'🔄 Re-test will use NEW questions to accurately measure improvement.' if is_retest else
             '💡 Questions target your specific weak concepts.'}
        </p>
    </div>
    """, unsafe_allow_html=True)

    use_ai = st.checkbox("Include AI-generated questions (requires API key)", value=is_gemini_available())

    if st.button(f"{'🔄 Start Re-Test' if is_retest else '💪 Start Practice'}", type="primary", use_container_width=True):
        # Get analysis for weak concepts
        analysis = analyze_incorrect_answers(db, user["id"], selected_topic.id)
        concepts_data = st.session_state.get(f"concepts_{selected_topic.id}", {})
        weak_concepts = concepts_data.get("weak_concepts", [selected_topic_name])

        # Get previously asked questions for re-test (use different ones)
        exclude_ids = []
        if is_retest:
            exclude_ids = get_previously_asked_question_ids(db, user["id"], selected_topic.id)

        # Get DB questions
        db_questions = get_questions(
            db, subject.id,
            topic_ids=[selected_topic.id],
            difficulty=adaptive_diff,
            count=num_questions,
            exclude_ids=exclude_ids
        )

        # If not enough DB questions, relax constraints
        if len(db_questions) < num_questions:
            extra = get_questions(
                db, subject.id,
                topic_ids=[selected_topic.id],
                count=num_questions - len(db_questions),
                exclude_ids=[q["id"] for q in db_questions] + exclude_ids
            )
            db_questions.extend(extra)

        ai_questions_formatted = []

        # Get AI questions if requested
        if use_ai and is_gemini_available():
            rag_context = retrieve_context(
                query=f"{selected_topic_name} {' '.join(weak_concepts[:2])}",
                student_id=user["id"],
                top_k=3
            )
            ai_count = min(3, num_questions)
            with st.spinner("Generating AI practice questions..."):
                ai_result = generate_practice_questions(
                    subject=subject.name,
                    topic=selected_topic_name,
                    weak_concepts=weak_concepts,
                    difficulty=adaptive_diff,
                    count=ai_count,
                    rag_context=rag_context,
                    language=language
                )

            if ai_result["success"]:
                # Add AI questions to DB for tracking
                added = add_ai_questions_to_db(db, ai_result["questions"], subject.id)
                for q_obj in added:
                    ai_questions_formatted.append({
                        "id": q_obj.id,
                        "topic_id": selected_topic.id,
                        "question_text": q_obj.question_text,
                        "option_a": q_obj.option_a,
                        "option_b": q_obj.option_b,
                        "option_c": q_obj.option_c,
                        "option_d": q_obj.option_d,
                        "correct_answer": q_obj.correct_answer,
                        "difficulty": q_obj.difficulty,
                        "explanation": q_obj.explanation,
                        "topic_name": selected_topic_name
                    })

        # Combine questions
        import random
        all_questions = db_questions + ai_questions_formatted
        random.shuffle(all_questions)
        final_questions = all_questions[:num_questions]

        if not final_questions:
            st.error("No practice questions available for this topic.")
            return

        st.session_state.practice_questions = final_questions
        st.session_state.practice_subject_id = subject.id
        st.session_state.practice_topic_id = selected_topic.id
        st.session_state.practice_topic_name = selected_topic_name
        st.session_state.practice_before_score = current_score
        st.session_state.practice_language = language
        st.session_state.practice_responses = {}
        st.session_state.practice_state = "taking"
        st.session_state.practice_is_retest = is_retest
        st.rerun()


def _show_practice_taking(user, db, is_retest):
    """Show practice questions."""
    questions = st.session_state.practice_questions
    topic_name = st.session_state.get("practice_topic_name", "")

    st.subheader(f"{'🔄 Re-Test' if is_retest else '💪 Practice'}: {topic_name}")
    st.progress(len(st.session_state.practice_responses) / max(len(questions), 1))
    st.caption(f"Answered: {len(st.session_state.practice_responses)} / {len(questions)}")

    for idx, q in enumerate(questions):
        ai_badge = " 🤖" if q.get("source") == "ai_generated" else ""
        difficulty_emoji = {"easy": "🟢", "medium": "🟡", "hard": "🔴"}.get(q.get("difficulty", "medium"), "🟡")

        st.markdown(f"**Q{idx+1}.{ai_badge}** {q['question_text']}  \n"
                    f"<small>{difficulty_emoji} {q.get('difficulty','medium').title()}</small>",
                    unsafe_allow_html=True)

        option_labels = [
            f"A. {q['option_a']}",
            f"B. {q['option_b']}",
            f"C. {q['option_c']}",
            f"D. {q['option_d']}"
        ]

        current = st.session_state.practice_responses.get(str(q["id"]))
        current_idx = None
        if current:
            letter_to_idx = {"A": 0, "B": 1, "C": 2, "D": 3}
            current_idx = letter_to_idx.get(current)

        selected = st.radio(
            f"Q{idx+1}",
            option_labels,
            key=f"pq_{q['id']}",
            index=current_idx,
            label_visibility="collapsed"
        )

        if selected:
            letter = selected.split(".")[0].strip()
            st.session_state.practice_responses[str(q["id"])] = letter

        st.markdown("---")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("❌ Cancel", use_container_width=True):
            st.session_state.practice_state = "setup"
            st.session_state.practice_mode = "practice"
            st.rerun()
    with col2:
        if st.button("✅ Submit", type="primary", use_container_width=True):
            if not st.session_state.practice_responses:
                st.error("Please answer at least one question.")
                return

            results = evaluate_quiz(
                db, user["id"],
                st.session_state.practice_subject_id,
                st.session_state.practice_responses,
                quiz_type="retest" if is_retest else "practice"
            )
            st.session_state.practice_results = results
            st.session_state.practice_state = "results"
            st.rerun()


def _show_practice_results(user, db, is_retest):
    """Show practice/retest results with improvement tracking."""
    results = st.session_state.practice_results
    topic_name = st.session_state.get("practice_topic_name", "")
    topic_id = st.session_state.get("practice_topic_id")
    before_score = st.session_state.get("practice_before_score", 0.0)

    if not results or not results.get("success"):
        st.error("Failed to evaluate.")
        st.session_state.practice_state = "setup"
        return

    after_score = results["percentage"]

    # Record improvement if re-test
    if is_retest and topic_id:
        record_learning_progress(db, user["id"], topic_id, before_score, after_score)

    improvement = after_score - before_score

    # Main result display
    emoji = "🎉" if after_score >= 75 else "📈" if after_score >= 50 else "💪"
    color = "#10B981" if after_score >= 75 else "#F59E0B" if after_score >= 50 else "#EF4444"
    impr_color = "#10B981" if improvement >= 0 else "#EF4444"
    impr_sign = "+" if improvement >= 0 else ""

    if is_retest:
        st.markdown(f"""
        <div style="text-align:center;padding:2rem;background:white;border-radius:16px;
                    box-shadow:0 4px 16px rgba(0,0,0,0.1);margin-bottom:2rem;">
            <h2>{emoji} Re-Test Complete: {topic_name}</h2>
            <div style="display:flex;justify-content:center;gap:3rem;margin:1.5rem 0">
                <div>
                    <div style="font-size:1rem;color:#6B7280">Before</div>
                    <div style="font-size:2.5rem;font-weight:700;color:#6B7280">{before_score:.0f}%</div>
                </div>
                <div style="font-size:2.5rem;color:#6B7280">→</div>
                <div>
                    <div style="font-size:1rem;color:#6B7280">After</div>
                    <div style="font-size:2.5rem;font-weight:700;color:{color}">{after_score:.0f}%</div>
                </div>
                <div>
                    <div style="font-size:1rem;color:#6B7280">Improvement</div>
                    <div style="font-size:2.5rem;font-weight:700;color:{impr_color}">{impr_sign}{improvement:.0f} pts</div>
                </div>
            </div>
            <p style="color:#6B7280">{results['score']} out of {results['total']} correct</p>
        </div>
        """, unsafe_allow_html=True)

        # Get AI feedback
        if is_gemini_available():
            feedback_key = f"feedback_{topic_id}_{after_score}"
            if feedback_key not in st.session_state:
                from ai.answer_evaluator import generate_improvement_feedback
                lang = st.session_state.get("practice_language", "English")
                fb = generate_improvement_feedback(topic_name, before_score, after_score, improvement, lang)
                if fb["success"]:
                    st.session_state[feedback_key] = fb["content"]

            feedback = st.session_state.get(feedback_key)
            if feedback:
                st.markdown(f"""
                <div class="hint-bubble">
                    <strong>🤖 AI Feedback:</strong><br>{feedback}
                </div>
                """, unsafe_allow_html=True)
    else:
        # Regular practice result
        st.markdown(f"""
        <div style="text-align:center;padding:2rem;background:white;border-radius:16px;
                    box-shadow:0 4px 16px rgba(0,0,0,0.1);margin-bottom:2rem;">
            <h2>{emoji} Practice Complete: {topic_name}</h2>
            <div style="font-size:4rem;font-weight:700;color:{color}">{after_score:.0f}%</div>
            <p style="color:#6B7280">{results['score']} out of {results['total']} correct</p>
        </div>
        """, unsafe_allow_html=True)

    # Question review
    with st.expander("📝 Review Answers"):
        for detail in results.get("details", []):
            icon = "✅" if detail["is_correct"] else "❌"
            exp_text = ""
            # Find explanation
            for q in st.session_state.get("practice_questions", []):
                if q["id"] == detail["question_id"]:
                    exp_text = q.get("explanation", "")
                    break

            st.markdown(f"""
            {icon} **{detail['question_text']}**
            - Your answer: **{detail['student_answer']}** | Correct: **{detail['correct_answer']}**
            {"- 💡 " + exp_text if exp_text and not detail['is_correct'] else ""}
            """)
            st.markdown("---")

    # Action buttons
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("🔄 Take Re-Test", use_container_width=True, type="primary"):
            st.session_state.practice_state = "setup"
            st.session_state.practice_mode = "retest"
            st.rerun()
    with col2:
        if st.button("📈 View Progress", use_container_width=True):
            st.session_state.page = "progress"
            st.session_state.practice_state = "setup"
            st.session_state.practice_mode = "practice"
            st.rerun()
    with col3:
        if st.button("🔍 Back to Weaknesses", use_container_width=True):
            st.session_state.page = "weaknesses"
            st.session_state.practice_state = "setup"
            st.session_state.practice_mode = "practice"
            st.rerun()
