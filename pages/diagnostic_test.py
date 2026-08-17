"""
Diagnostic Test page: quiz selection, taking, and evaluation.
"""
import streamlit as st
from backend.database import get_session
from backend.quiz_engine import (get_subjects, get_topics_for_subject,
                                  get_diagnostic_questions, evaluate_quiz)
from backend.models import Subject
from utils.helpers import require_auth, get_status_emoji


def show_diagnostic_test():
    user = require_auth()

    st.markdown('<div class="main-header"><h1>📝 Diagnostic Test</h1>'
                '<p>Assess your knowledge to identify strengths and weaknesses</p></div>',
                unsafe_allow_html=True)

    # Initialize quiz state
    if "quiz_state" not in st.session_state:
        st.session_state.quiz_state = "setup"  # setup, taking, results
    if "quiz_questions" not in st.session_state:
        st.session_state.quiz_questions = []
    if "quiz_responses" not in st.session_state:
        st.session_state.quiz_responses = {}
    if "quiz_results" not in st.session_state:
        st.session_state.quiz_results = None

    if st.session_state.quiz_state == "setup":
        _show_quiz_setup(user)
    elif st.session_state.quiz_state == "taking":
        _show_quiz_taking(user)
    elif st.session_state.quiz_state == "results":
        _show_quiz_results(user)


def _show_quiz_setup(user):
    """Show quiz configuration."""
    db = get_session()
    try:
        subjects = get_subjects(db)
        if not subjects:
            st.warning("No subjects available.")
            return

        st.subheader("📋 Configure Your Test")

        col1, col2 = st.columns(2)
        with col1:
            subject_names = [s["name"] for s in subjects]
            selected_subject = st.selectbox("Select Subject", subject_names)
            subject = next(s for s in subjects if s["name"] == selected_subject)

        with col2:
            num_questions = st.slider("Number of Questions", 5, 30, 10)

        topics = get_topics_for_subject(db, subject["id"])
        topic_names = [t["name"] for t in topics]

        st.multiselect(
            "Topics (leave empty for all topics)",
            topic_names,
            key="selected_topics_filter"
        )

        st.markdown("---")
        st.markdown("""
        **ℹ️ How it works:**
        - Questions are sampled across topics and difficulties
        - Your performance is analyzed per topic
        - Results identify your strengths and weaknesses
        - Personalized learning follows based on your results
        """)

        if st.button("🚀 Start Test", type="primary", use_container_width=True):
            # Get questions
            selected_topic_names = st.session_state.get("selected_topics_filter", [])
            if selected_topic_names:
                topic_ids = [t["id"] for t in topics if t["name"] in selected_topic_names]
            else:
                topic_ids = None

            if topic_ids:
                from backend.quiz_engine import get_questions
                questions = get_questions(db, subject["id"], topic_ids=topic_ids, count=num_questions)
            else:
                questions = get_diagnostic_questions(db, subject["id"], count=num_questions)

            if not questions:
                st.error("No questions available for the selected criteria.")
                return

            st.session_state.quiz_questions = questions
            st.session_state.quiz_subject_id = subject["id"]
            st.session_state.quiz_subject_name = subject["name"]
            st.session_state.quiz_responses = {}
            st.session_state.quiz_state = "taking"
            st.rerun()
    finally:
        db.close()


def _show_quiz_taking(user):
    """Show the quiz questions."""
    questions = st.session_state.quiz_questions

    if not questions:
        st.session_state.quiz_state = "setup"
        st.rerun()
        return

    st.subheader(f"📝 {st.session_state.quiz_subject_name} — Diagnostic Test")
    st.progress(len(st.session_state.quiz_responses) / len(questions))
    st.caption(f"Answered: {len(st.session_state.quiz_responses)} / {len(questions)}")

    for idx, q in enumerate(questions):
        with st.container():
            difficulty_emoji = {"easy": "🟢", "medium": "🟡", "hard": "🔴"}.get(q["difficulty"], "🟡")
            st.markdown(f"**Q{idx+1}.** {q['question_text']}  \n"
                        f"<small>{difficulty_emoji} {q['difficulty'].title()} | 📌 {q['topic_name']}</small>",
                        unsafe_allow_html=True)

            options = {
                "A": q["option_a"],
                "B": q["option_b"],
                "C": q["option_c"],
                "D": q["option_d"]
            }

            # Format options for radio
            option_labels = [f"{k}. {v}" for k, v in options.items()]
            current = st.session_state.quiz_responses.get(str(q["id"]))
            current_idx = None
            if current:
                try:
                    current_idx = list(options.keys()).index(current)
                except ValueError:
                    current_idx = None

            selected = st.radio(
                f"Select answer for Q{idx+1}",
                option_labels,
                key=f"q_{q['id']}",
                index=current_idx,
                label_visibility="collapsed"
            )

            if selected:
                letter = selected.split(".")[0].strip()
                st.session_state.quiz_responses[str(q["id"])] = letter

            st.markdown("---")

    # Submit
    col1, col2 = st.columns(2)
    with col1:
        if st.button("❌ Cancel", use_container_width=True):
            st.session_state.quiz_state = "setup"
            st.session_state.quiz_questions = []
            st.session_state.quiz_responses = {}
            st.rerun()

    with col2:
        unanswered = len(questions) - len(st.session_state.quiz_responses)
        label = "✅ Submit Test" if unanswered == 0 else f"✅ Submit ({unanswered} unanswered)"
        if st.button(label, type="primary", use_container_width=True):
            if not st.session_state.quiz_responses:
                st.error("Please answer at least one question.")
                return

            db = get_session()
            try:
                results = evaluate_quiz(
                    db, user["id"],
                    st.session_state.quiz_subject_id,
                    st.session_state.quiz_responses,
                    quiz_type="diagnostic"
                )
                st.session_state.quiz_results = results
                st.session_state.quiz_state = "results"
                st.rerun()
            finally:
                db.close()


def _show_quiz_results(user):
    """Show quiz results with topic-wise breakdown."""
    results = st.session_state.quiz_results

    if not results or not results.get("success"):
        st.error("Failed to evaluate quiz.")
        st.session_state.quiz_state = "setup"
        return

    # Overall score
    pct = results["percentage"]
    emoji = "🎉" if pct >= 75 else "📈" if pct >= 50 else "💪"
    color = "#10B981" if pct >= 75 else "#F59E0B" if pct >= 50 else "#EF4444"

    st.markdown(f"""
    <div style="text-align:center; padding:2rem; background:white; border-radius:16px;
                box-shadow:0 4px 16px rgba(0,0,0,0.1); margin-bottom:2rem;">
        <h2>{emoji} Diagnostic Test Complete!</h2>
        <div style="font-size:4rem; font-weight:700; color:{color};">{pct:.0f}%</div>
        <p style="color:#6B7280;">You answered {results['score']} out of {results['total']} correctly</p>
    </div>
    """, unsafe_allow_html=True)

    # Topic breakdown
    st.subheader("📊 Topic-wise Performance")
    import plotly.graph_objects as go

    topic_scores = results.get("topic_scores", {})
    if topic_scores:
        topics = []
        scores = []
        colors = []
        for tid, data in topic_scores.items():
            topics.append(data["topic_name"])
            scores.append(data["percentage"])
            if data["percentage"] >= 75:
                colors.append("#10B981")
            elif data["percentage"] >= 50:
                colors.append("#F59E0B")
            else:
                colors.append("#EF4444")

        fig = go.Figure(data=[
            go.Bar(x=topics, y=scores, marker_color=colors,
                   text=[f"{s:.0f}%" for s in scores], textposition='outside')
        ])
        fig.update_layout(
            yaxis_title="Score (%)", yaxis_range=[0, 110],
            height=400, margin=dict(t=20),
            plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)'
        )
        fig.add_hline(y=75, line_dash="dash", line_color="#10B981", annotation_text="Strong")
        fig.add_hline(y=50, line_dash="dash", line_color="#F59E0B", annotation_text="Average")
        st.plotly_chart(fig, use_container_width=True)

        # Detailed topic breakdown
        for tid, data in topic_scores.items():
            status = "strong" if data["percentage"] >= 75 else "average" if data["percentage"] >= 50 else "weak"
            emoji = get_status_emoji(status)
            st.markdown(
                f'<div class="topic-card {status}">'
                f'<strong>{emoji} {data["topic_name"]}</strong> — '
                f'{data["percentage"]:.0f}% '
                f'({data["correct"]}/{data["total"]} correct)'
                f'</div>',
                unsafe_allow_html=True
            )

    # Detailed question review
    with st.expander("📝 Review Your Answers"):
        for detail in results.get("details", []):
            icon = "✅" if detail["is_correct"] else "❌"
            st.markdown(f"""
            {icon} **{detail['question_text']}**
            - Your answer: **{detail['student_answer']}**
            - Correct answer: **{detail['correct_answer']}**
            - Topic: {detail['topic_name']} | Difficulty: {detail['difficulty']}
            """)
            st.markdown("---")

    # Action buttons
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("🔍 View Weaknesses", use_container_width=True):
            st.session_state.page = "weaknesses"
            st.session_state.quiz_state = "setup"
            st.rerun()
    with col2:
        if st.button("📚 Start Learning", use_container_width=True):
            st.session_state.page = "remedial_learning"
            st.session_state.quiz_state = "setup"
            st.rerun()
    with col3:
        if st.button("📝 Take Another Test", use_container_width=True):
            st.session_state.quiz_state = "setup"
            st.session_state.quiz_questions = []
            st.session_state.quiz_responses = {}
            st.session_state.quiz_results = None
            st.rerun()
