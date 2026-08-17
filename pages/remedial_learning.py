"""
Remedial Learning page: personalized AI-generated learning material.
"""
import streamlit as st
from backend.database import get_session
from backend.models import Subject, Topic, TopicPerformance
from backend.weakness_detection import analyze_incorrect_answers
from ai.remedial_generator import generate_remedial_content, analyze_weak_concepts
from ai.gemini_client import is_gemini_available
from rag.retriever import retrieve_context
from utils.helpers import require_auth


def show_remedial_learning():
    user = require_auth()
    db = get_session()
    try:
        st.markdown('<div class="main-header"><h1>📚 Remedial Learning</h1>'
                    '<p>Personalized AI-generated explanations tailored to your weaknesses</p></div>',
                    unsafe_allow_html=True)

        if not is_gemini_available():
            st.warning("⚠️ **AI features are temporarily unavailable.** Basic learning features are still available.")

        subjects = db.query(Subject).all()
        if not subjects:
            st.warning("No subjects available.")
            return

        subject = subjects[0]

        # Topic selection
        col1, col2 = st.columns([2, 1])
        with col1:
            topics = db.query(Topic).filter(Topic.subject_id == subject.id).all()
            topic_names = [t.name for t in topics]

            # Pre-select from weakness page navigation
            prefill_name = st.session_state.get("selected_topic_name", "")
            default_idx = topic_names.index(prefill_name) if prefill_name in topic_names else 0

            selected_topic_name = st.selectbox(
                "Select Topic to Learn",
                topic_names,
                index=default_idx
            )

        with col2:
            language = st.selectbox("Language", ["English", "Hindi", "Kannada"])

        selected_topic = next((t for t in topics if t.name == selected_topic_name), None)
        if not selected_topic:
            return

        # Get performance data
        tp = db.query(TopicPerformance).filter(
            TopicPerformance.student_id == user["id"],
            TopicPerformance.topic_id == selected_topic.id
        ).first()

        score = tp.latest_score if tp else 0.0

        # Get analysis of incorrect answers
        analysis = analyze_incorrect_answers(db, user["id"], selected_topic.id)
        incorrect_answers = analysis.get("incorrect_answers", [])

        # Get weak concepts
        concept_key = f"concepts_{selected_topic.id}"
        if concept_key not in st.session_state and incorrect_answers:
            result = analyze_weak_concepts(selected_topic_name, incorrect_answers, score)
            if result["success"]:
                st.session_state[concept_key] = result["data"]

        concepts_data = st.session_state.get(concept_key, {})
        weak_concepts = concepts_data.get("weak_concepts", [selected_topic_name])

        # Topic info card
        status_color = "#10B981" if score >= 75 else "#F59E0B" if score >= 50 else "#EF4444"
        level = "Beginner" if score < 50 else "Intermediate" if score <= 75 else "Advanced"

        st.markdown(f"""
        <div style="background:white;border-radius:16px;padding:1.5rem;
                    box-shadow:0 4px 16px rgba(0,0,0,0.08);margin-bottom:1.5rem;
                    border-left:6px solid {status_color};">
            <h3 style="margin:0">📌 {selected_topic_name}</h3>
            <p style="color:#6B7280;margin:0.5rem 0 0 0">
                Current Score: <strong style="color:{status_color}">{score:.0f}%</strong> &nbsp;|&nbsp;
                Level: <strong>{level}</strong> &nbsp;|&nbsp;
                {analysis['incorrect_count']} incorrect answers analyzed
            </p>
        </div>
        """, unsafe_allow_html=True)

        # Weak concepts display
        if weak_concepts:
            st.markdown("**🧠 Focus Areas:**")
            cols = st.columns(min(len(weak_concepts), 3))
            for i, concept in enumerate(weak_concepts):
                with cols[i % 3]:
                    st.markdown(f"""
                    <div style="background:linear-gradient(135deg,#EEF2FF,#E0E7FF);
                                border-radius:10px;padding:0.8rem;text-align:center;
                                font-size:0.9rem;font-weight:600;color:#3730A3;margin:0.3rem 0">
                        🎯 {concept}
                    </div>
                    """, unsafe_allow_html=True)

        st.markdown("---")

        # RAG context
        rag_context = retrieve_context(
            query=f"{selected_topic_name} {' '.join(weak_concepts[:2])}",
            student_id=user["id"],
            top_k=4
        )
        if rag_context:
            st.info("📄 **Using your uploaded study material** as additional context.")

        # Generate remedial content button
        content_key = f"remedial_{selected_topic.id}_{language}_{score}"
        if content_key not in st.session_state:
            if st.button("🚀 Generate Personalized Learning Material", type="primary", use_container_width=True):
                with st.spinner("✨ Generating personalized remedial content..."):
                    result = generate_remedial_content(
                        subject=subject.name,
                        topic=selected_topic_name,
                        weak_concepts=weak_concepts,
                        score=score,
                        incorrect_answers=incorrect_answers[:5],
                        rag_context=rag_context,
                        language=language
                    )
                    if result["success"]:
                        st.session_state[content_key] = result["content"]
                    else:
                        st.error(f"Failed to generate content: {result['error']}")
        else:
            # Clear button
            if st.button("🔄 Regenerate Content"):
                if content_key in st.session_state:
                    del st.session_state[content_key]
                st.rerun()

        # Show content
        if content_key in st.session_state:
            content = st.session_state[content_key]
            st.markdown("""
            <div style="background:white;border-radius:16px;padding:2rem;
                        box-shadow:0 4px 16px rgba(0,0,0,0.08);">
            """, unsafe_allow_html=True)
            st.markdown(content)
            st.markdown("</div>", unsafe_allow_html=True)

            st.markdown("---")

            # Action buttons after reading
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("🤖 Ask a Doubt", use_container_width=True):
                    st.session_state.prefill_topic = selected_topic_name
                    st.session_state.page = "ask_ai"
                    st.rerun()
            with col2:
                if st.button("💪 Practice Questions", use_container_width=True):
                    st.session_state.practice_topic_id = selected_topic.id
                    st.session_state.practice_topic_name = selected_topic_name
                    st.session_state.page = "practice"
                    st.rerun()
            with col3:
                if st.button("📝 Take Re-test", use_container_width=True):
                    st.session_state.retest_topic_id = selected_topic.id
                    st.session_state.retest_topic_name = selected_topic_name
                    st.session_state.page = "practice"
                    st.session_state.practice_mode = "retest"
                    st.rerun()

    finally:
        db.close()
