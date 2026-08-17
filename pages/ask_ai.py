"""
Ask AI page: Direct Mode and Guided Learning Mode doubt solver.
"""
import streamlit as st
from backend.database import get_session
from backend.models import Subject, Topic, Doubt, GuidedAttempt
from ai.guided_tutor import get_direct_answer, GuidedSession
from ai.gemini_client import is_gemini_available
from rag.retriever import retrieve_context
from utils.helpers import require_auth


def show_ask_ai():
    user = require_auth()
    db = get_session()
    try:
        st.markdown('<div class="main-header"><h1>🤖 Ask AI Tutor</h1>'
                    '<p>Get guidance — the AI will help you <em>think</em>, not just give answers</p></div>',
                    unsafe_allow_html=True)

        if not is_gemini_available():
            st.error("⚠️ **AI Tutor is unavailable.** Please configure your GEMINI_API_KEY in the .env file.")
            return

        # Setup form
        subjects = db.query(Subject).all()
        if not subjects:
            st.warning("No subjects available.")
            return

        subject = subjects[0]
        topics = db.query(Topic).filter(Topic.subject_id == subject.id).all()
        topic_names = [t.name for t in topics]

        # Pre-fill topic from navigation
        prefill_topic = st.session_state.get("prefill_topic", "")
        default_topic_idx = topic_names.index(prefill_topic) if prefill_topic in topic_names else 0

        col1, col2, col3 = st.columns(3)
        with col1:
            selected_topic = st.selectbox("Topic", topic_names, index=default_topic_idx)
        with col2:
            mode = st.radio("Learning Mode", ["🎯 Guided Mode", "💡 Direct Mode"])
        with col3:
            language = st.selectbox("Language", ["English", "Hindi", "Kannada"])

        is_guided = "Guided" in mode

        # Mode explanation
        if is_guided:
            st.markdown("""
            <div class="hint-bubble">
                <strong>🎯 Guided Learning Mode</strong><br>
                The AI will give you hints and guide you to the answer step by step.
                You'll submit attempts and receive targeted feedback.
                This builds deeper understanding than just reading an answer!
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div style="background:linear-gradient(135deg,#F0FDF4,#DCFCE7);border-radius:16px;
                        padding:1.2rem;margin:0.8rem 0;border-left:4px solid #10B981;">
                <strong>💡 Direct Mode</strong><br>
                Get a complete explanation with examples right away.
            </div>
            """, unsafe_allow_html=True)

        # Question input
        question_placeholder = "e.g., Why does Random Forest use multiple decision trees?"
        question = st.text_area(
            "Your Question / Doubt",
            placeholder=question_placeholder,
            height=100,
            value=st.session_state.get("prefill_question", "")
        )

        # Clear prefill after use
        if "prefill_question" in st.session_state:
            del st.session_state["prefill_question"]

        if not is_guided:
            # ========== DIRECT MODE ==========
            if st.button("💡 Get Answer", type="primary", use_container_width=True):
                if not question.strip():
                    st.error("Please enter your question.")
                    return

                # Save doubt to DB
                topic_obj = next((t for t in topics if t.name == selected_topic), None)
                doubt = Doubt(
                    student_id=user["id"],
                    topic_id=topic_obj.id if topic_obj else None,
                    question=question.strip(),
                    mode="direct"
                )
                db.add(doubt)
                db.commit()

                # Retrieve RAG context
                rag_context = retrieve_context(
                    query=question,
                    student_id=user["id"],
                    top_k=4
                )

                with st.spinner("Generating answer..."):
                    result = get_direct_answer(
                        question=question,
                        subject=subject.name,
                        topic=selected_topic,
                        rag_context=rag_context,
                        language=language
                    )

                if result["success"]:
                    st.markdown("""
                    <div style="background:white;border-radius:16px;padding:2rem;
                                box-shadow:0 4px 16px rgba(0,0,0,0.08);">
                    """, unsafe_allow_html=True)
                    st.markdown("### 💡 AI Response")
                    st.markdown(result["content"])
                    st.markdown("</div>", unsafe_allow_html=True)

                    if rag_context:
                        st.caption("📄 This response uses context from your uploaded study material.")

                    doubt.resolved = True
                    db.commit()
                else:
                    st.error(f"Error: {result['error']}")

        else:
            # ========== GUIDED MODE ==========
            _show_guided_mode(user, db, subject, topics, selected_topic, question, language)

    finally:
        db.close()


def _show_guided_mode(user, db, subject, topics, selected_topic, question, language):
    """Handle the guided tutoring session."""

    # Initialize guided session in session state
    if "guided_session" not in st.session_state:
        st.session_state.guided_session = None
    if "guided_doubt_id" not in st.session_state:
        st.session_state.guided_doubt_id = None

    session = st.session_state.guided_session

    # Start new session button
    if session is None:
        if st.button("🎯 Start Guided Session", type="primary", use_container_width=True):
            if not question.strip():
                st.error("Please enter your question.")
                return

            # Save doubt
            topic_obj = next((t for t in topics if t.name == selected_topic), None)
            doubt = Doubt(
                student_id=user["id"],
                topic_id=topic_obj.id if topic_obj else None,
                question=question.strip(),
                mode="guided"
            )
            db.add(doubt)
            db.commit()
            st.session_state.guided_doubt_id = doubt.id

            # Retrieve RAG context
            rag_context = retrieve_context(
                query=question,
                student_id=user["id"],
                top_k=4
            )

            # Create guided session
            new_session = GuidedSession(
                question=question.strip(),
                topic=selected_topic,
                subject=subject.name,
                rag_context=rag_context,
                language=language
            )

            # Get first hint automatically
            with st.spinner("Getting your first hint..."):
                hint_result = new_session.get_next_hint()

            if hint_result["success"]:
                st.session_state.guided_session = new_session.to_dict()
                # Save hint to DB
                ga = GuidedAttempt(
                    doubt_id=doubt.id,
                    attempt_number=1,
                    hint_number=1,
                    ai_hint=hint_result["content"]
                )
                db.add(ga)
                db.commit()
                st.rerun()
            else:
                st.error(f"Error: {hint_result['error']}")

    else:
        # ── Active guided session ──
        session_obj = GuidedSession.from_dict(session)

        st.markdown("---")
        st.markdown(f"**Question:** _{session_obj.question}_")
        st.markdown(f"**Topic:** {session_obj.topic} | **Hints used:** {session_obj.hint_number}")

        # Render conversation history
        for i, attempt in enumerate(session_obj.attempts):
            # Student attempt bubble
            st.markdown(f"""
            <div class="student-bubble">
                <strong>🧑 Your Attempt {i+1}:</strong><br>{attempt['response']}
            </div>
            """, unsafe_allow_html=True)
            # AI evaluation
            if attempt.get("evaluation"):
                st.markdown(f"""
                <div class="evaluation-bubble">
                    <strong>🤖 AI Feedback:</strong><br>{attempt['evaluation']}
                </div>
                """, unsafe_allow_html=True)

        # Current hint
        if session_obj.current_hint:
            is_final = session_obj.final_revealed
            hint_label = "🎓 Full Explanation" if is_final else f"💡 Hint {session_obj.hint_number}"
            st.markdown(f"""
            <div class="hint-bubble">
                <strong>{hint_label}:</strong><br>{session_obj.current_hint}
            </div>
            """, unsafe_allow_html=True)

        # If final explanation was revealed
        if session_obj.final_revealed:
            st.success("✅ Great work completing this guided session! The concept has been fully explained.")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("💪 Practice Now", use_container_width=True):
                    st.session_state.guided_session = None
                    st.session_state.page = "practice"
                    st.rerun()
            with col2:
                if st.button("🔄 New Question", use_container_width=True):
                    st.session_state.guided_session = None
                    st.session_state.guided_doubt_id = None
                    st.rerun()
            return

        # Student response area
        st.markdown("---")
        col_input, col_btns = st.columns([3, 1])
        with col_input:
            student_response = st.text_area(
                "Your attempt / response",
                placeholder="Type your attempt based on the hint above...",
                height=100,
                key=f"student_resp_{session_obj.hint_number}"
            )

        with col_btns:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("✅ Submit Attempt", use_container_width=True, type="primary"):
                if not student_response.strip():
                    st.error("Please write your attempt.")
                else:
                    with st.spinner("Evaluating your attempt..."):
                        eval_result = session_obj.submit_attempt(student_response.strip())

                    if eval_result["success"]:
                        eval_data = eval_result["data"]
                        is_correct = eval_data.get("is_correct", False)

                        # Save to DB
                        ga = GuidedAttempt(
                            doubt_id=st.session_state.guided_doubt_id,
                            attempt_number=len(session_obj.attempts),
                            hint_number=session_obj.hint_number,
                            student_response=student_response,
                            ai_evaluation=eval_data.get("feedback", ""),
                            is_correct=is_correct
                        )
                        db.add(ga)

                        if is_correct:
                            # Mark doubt resolved
                            if st.session_state.guided_doubt_id:
                                doubt = db.query(Doubt).filter(
                                    Doubt.id == st.session_state.guided_doubt_id
                                ).first()
                                if doubt:
                                    doubt.resolved = True
                            db.commit()
                            st.session_state.guided_session = session_obj.to_dict()
                            st.rerun()
                        else:
                            # Get next hint
                            if len(session_obj.attempts) >= 2 or session_obj.hint_number >= 2:
                                with st.spinner("Getting next hint..."):
                                    hint_result = session_obj.get_next_hint()
                                if hint_result["success"]:
                                    ga2 = GuidedAttempt(
                                        doubt_id=st.session_state.guided_doubt_id,
                                        attempt_number=len(session_obj.attempts),
                                        hint_number=session_obj.hint_number,
                                        ai_hint=hint_result["content"]
                                    )
                                    db.add(ga2)
                            db.commit()
                            st.session_state.guided_session = session_obj.to_dict()
                            st.rerun()
                    else:
                        st.error(f"Evaluation error: {eval_result['error']}")

            if st.button("💡 Get Next Hint", use_container_width=True):
                with st.spinner("Getting next hint..."):
                    hint_result = session_obj.get_next_hint()
                if hint_result["success"]:
                    ga = GuidedAttempt(
                        doubt_id=st.session_state.guided_doubt_id,
                        attempt_number=len(session_obj.attempts),
                        hint_number=session_obj.hint_number,
                        ai_hint=hint_result["content"]
                    )
                    db.add(ga)
                    db.commit()
                    st.session_state.guided_session = session_obj.to_dict()
                    st.rerun()
                else:
                    st.error(hint_result["error"])

            if st.button("❌ End Session", use_container_width=True):
                st.session_state.guided_session = None
                st.session_state.guided_doubt_id = None
                st.rerun()
