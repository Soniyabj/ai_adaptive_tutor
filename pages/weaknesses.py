"""
My Weaknesses page: displays weak topics with concept analysis and action buttons.
"""
import streamlit as st
from backend.database import get_session
from backend.weakness_detection import get_student_weaknesses, analyze_incorrect_answers
from backend.models import Subject, TopicPerformance, Topic
from ai.remedial_generator import analyze_weak_concepts
from utils.helpers import require_auth, get_status_emoji, get_status_label


def show_weaknesses():
    user = require_auth()
    db = get_session()
    try:
        st.markdown('<div class="main-header"><h1>🔍 My Weaknesses</h1>'
                    '<p>Understand exactly what needs improvement</p></div>',
                    unsafe_allow_html=True)

        subjects = db.query(Subject).all()
        if not subjects:
            st.warning("No subjects available.")
            return

        subject = subjects[0]

        weaknesses = get_student_weaknesses(db, user["id"], subject.id)

        # Summary counts
        total_weak = len(weaknesses["weak"])
        total_avg = len(weaknesses["average"])
        total_strong = len(weaknesses["strong"])

        if total_weak == 0 and total_avg == 0 and total_strong == 0:
            st.info("🚀 No quiz data yet! Take a Diagnostic Test first to identify your weaknesses.")
            if st.button("📝 Take Diagnostic Test", type="primary"):
                st.session_state.page = "diagnostic_test"
                st.rerun()
            return

        # Stats row
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown(f'<div class="metric-card"><div class="metric-value" '
                        f'style="color:#EF4444;-webkit-text-fill-color:#EF4444">{total_weak}</div>'
                        '<div class="metric-label">🔴 Needs Attention</div></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="metric-card"><div class="metric-value" '
                        f'style="color:#F59E0B;-webkit-text-fill-color:#F59E0B">{total_avg}</div>'
                        '<div class="metric-label">🟡 Average</div></div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="metric-card"><div class="metric-value" '
                        f'style="color:#10B981;-webkit-text-fill-color:#10B981">{total_strong}</div>'
                        '<div class="metric-label">🟢 Strong</div></div>', unsafe_allow_html=True)

        st.markdown("---")

        # Weak topics section
        if weaknesses["weak"]:
            st.subheader("🔴 Topics Needing Attention")
            for tp in weaknesses["weak"]:
                _render_topic_card(user, db, tp, "weak")

        # Average topics section
        if weaknesses["average"]:
            st.subheader("🟡 Average Topics")
            for tp in weaknesses["average"]:
                _render_topic_card(user, db, tp, "average")

        # Strong topics section
        if weaknesses["strong"]:
            with st.expander(f"🟢 Strong Topics ({total_strong})"):
                for tp in weaknesses["strong"]:
                    st.markdown(
                        f'<div class="topic-card strong">'
                        f'<strong>🟢 {tp["topic_name"]}</strong> — '
                        f'{tp["latest_score"]:.0f}% | {tp["attempt_count"]} attempt(s)'
                        f'</div>',
                        unsafe_allow_html=True
                    )

    finally:
        db.close()


def _render_topic_card(user, db, tp, status):
    """Render a detailed topic card with actions."""
    with st.container():
        col1, col2 = st.columns([3, 1])

        with col1:
            emoji = get_status_emoji(status)
            st.markdown(
                f'<div class="topic-card {status}">'
                f'<strong style="font-size:1.1rem">{emoji} {tp["topic_name"]}</strong><br>'
                f'<span style="color:#374151">Score: {tp["latest_score"]:.0f}% &nbsp;|&nbsp; '
                f'Avg: {tp["average_score"]:.0f}% &nbsp;|&nbsp; '
                f'{tp["attempt_count"]} attempt(s)</span>'
                f'</div>',
                unsafe_allow_html=True
            )

            # Analyze incorrect answers and show weak concepts
            analysis = analyze_incorrect_answers(db, user["id"], tp["topic_id"])

            if analysis["incorrect_count"] > 0:
                # Show AI-analyzed weak concepts
                concept_key = f"concepts_{tp['topic_id']}"
                if concept_key not in st.session_state:
                    with st.spinner("Analyzing weak concepts..."):
                        result = analyze_weak_concepts(
                            tp["topic_name"],
                            analysis["incorrect_answers"],
                            tp["latest_score"]
                        )
                        if result["success"]:
                            st.session_state[concept_key] = result["data"]
                        else:
                            st.session_state[concept_key] = {
                                "weak_concepts": ["General concepts need review"],
                                "reason": "Review your answers for this topic.",
                                "severity": "medium"
                            }

                concepts_data = st.session_state.get(concept_key, {})
                if concepts_data:
                    st.markdown("**🧠 Likely weak concepts:**")
                    for concept in concepts_data.get("weak_concepts", []):
                        st.markdown(f"  • {concept}")
                    if concepts_data.get("reason"):
                        st.caption(f"💡 {concepts_data['reason']}")

                # Difficulty breakdown
                diff = analysis["difficulty_breakdown"]
                easy_pct = (diff["easy"]["correct"] / diff["easy"]["total"] * 100) if diff["easy"]["total"] > 0 else None
                med_pct = (diff["medium"]["correct"] / diff["medium"]["total"] * 100) if diff["medium"]["total"] > 0 else None
                hard_pct = (diff["hard"]["correct"] / diff["hard"]["total"] * 100) if diff["hard"]["total"] > 0 else None

                diff_parts = []
                if easy_pct is not None:
                    diff_parts.append(f"Easy: {easy_pct:.0f}%")
                if med_pct is not None:
                    diff_parts.append(f"Medium: {med_pct:.0f}%")
                if hard_pct is not None:
                    diff_parts.append(f"Hard: {hard_pct:.0f}%")
                if diff_parts:
                    st.caption("📊 " + " | ".join(diff_parts))

        with col2:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("📚 Start Learning", key=f"learn_{tp['topic_id']}", use_container_width=True):
                st.session_state.selected_topic_id = tp["topic_id"]
                st.session_state.selected_topic_name = tp["topic_name"]
                st.session_state.selected_topic_score = tp["latest_score"]
                st.session_state.page = "remedial_learning"
                st.rerun()

            if st.button("🤖 Ask AI", key=f"ask_{tp['topic_id']}", use_container_width=True):
                st.session_state.prefill_topic = tp["topic_name"]
                st.session_state.page = "ask_ai"
                st.rerun()

            if st.button("💪 Practice", key=f"practice_{tp['topic_id']}", use_container_width=True):
                st.session_state.practice_topic_id = tp["topic_id"]
                st.session_state.practice_topic_name = tp["topic_name"]
                st.session_state.page = "practice"
                st.rerun()

        st.markdown("---")
