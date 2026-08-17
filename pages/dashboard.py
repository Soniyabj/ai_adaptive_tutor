"""
Dashboard page: student overview with metrics, topic performance, recommendations.
"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from backend.database import get_session
from backend.performance import get_overall_stats, get_topic_performance_data, get_quiz_history
from backend.recommendations import get_next_recommendation
from backend.models import Subject
from utils.helpers import require_auth, get_status_emoji, get_status_label, get_status_color


def show_dashboard():
    user = require_auth()
    db = get_session()
    try:
        st.markdown(f'<div class="main-header"><h1>📊 Welcome, {user["name"]}!</h1>'
                    '<p>Your personalized learning dashboard</p></div>',
                    unsafe_allow_html=True)

        # Get stats
        stats = get_overall_stats(db, user["id"])

        # Metric cards
        c1, c2, c3, c4, c5 = st.columns(5)
        with c1:
            st.markdown(f'<div class="metric-card"><div class="metric-value">{stats["average_score"]:.0f}%</div>'
                        '<div class="metric-label">Overall Score</div></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="metric-card"><div class="metric-value">{stats["total_quizzes"]}</div>'
                        '<div class="metric-label">Quizzes Taken</div></div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="metric-card"><div class="metric-value" style="color:#10B981;-webkit-text-fill-color:#10B981">{stats["strong_count"]}</div>'
                        '<div class="metric-label">Strong Topics</div></div>', unsafe_allow_html=True)
        with c4:
            st.markdown(f'<div class="metric-card"><div class="metric-value" style="color:#F59E0B;-webkit-text-fill-color:#F59E0B">{stats["average_count"]}</div>'
                        '<div class="metric-label">Average Topics</div></div>', unsafe_allow_html=True)
        with c5:
            st.markdown(f'<div class="metric-card"><div class="metric-value" style="color:#EF4444;-webkit-text-fill-color:#EF4444">{stats["weak_count"]}</div>'
                        '<div class="metric-label">Needs Attention</div></div>', unsafe_allow_html=True)

        st.markdown("---")

        # Only show detailed content if there's data
        if stats["total_quizzes"] == 0:
            st.info("🚀 **Get started!** Take a Diagnostic Test to assess your knowledge and unlock personalized learning.")
            if st.button("📝 Start Diagnostic Test", type="primary", use_container_width=True):
                st.session_state.page = "diagnostic_test"
                st.rerun()
            return

        # Two column layout
        col1, col2 = st.columns([2, 1])

        with col1:
            st.subheader("📊 Topic Performance")
            # Get subject
            subjects = db.query(Subject).all()
            if subjects:
                subject = subjects[0]
                perf_data = get_topic_performance_data(db, user["id"], subject.id)

                if perf_data:
                    # Bar chart
                    topics = [p["topic_name"] for p in perf_data]
                    scores = [p["latest_score"] for p in perf_data]
                    colors = [get_status_color(p["status"]) for p in perf_data]

                    fig = go.Figure(data=[
                        go.Bar(x=topics, y=scores, marker_color=colors,
                               text=[f"{s:.0f}%" for s in scores],
                               textposition='outside')
                    ])
                    fig.update_layout(
                        yaxis_title="Score (%)",
                        yaxis_range=[0, 110],
                        height=400,
                        margin=dict(t=20, b=20),
                        plot_bgcolor='rgba(0,0,0,0)',
                        paper_bgcolor='rgba(0,0,0,0)',
                    )
                    fig.add_hline(y=75, line_dash="dash", line_color="#10B981",
                                  annotation_text="Strong (75%)")
                    fig.add_hline(y=50, line_dash="dash", line_color="#F59E0B",
                                  annotation_text="Average (50%)")
                    st.plotly_chart(fig, use_container_width=True)

                    # Topic list
                    for p in sorted(perf_data, key=lambda x: x["latest_score"]):
                        emoji = get_status_emoji(p["status"])
                        label = get_status_label(p["status"])
                        st.markdown(
                            f'<div class="topic-card {p["status"]}">'
                            f'<strong>{emoji} {p["topic_name"]}</strong> — '
                            f'{p["latest_score"]:.1f}% '
                            f'<span class="badge-{p["status"]}">{label}</span> '
                            f'({p["attempt_count"]} attempt{"s" if p["attempt_count"] != 1 else ""})'
                            f'</div>',
                            unsafe_allow_html=True
                        )

        with col2:
            # Recommendation
            st.subheader("🎯 Next Recommendation")
            if subjects:
                rec = get_next_recommendation(db, user["id"], subjects[0].id)
                if rec.get("topic_name"):
                    priority_color = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(
                        rec.get("priority", "medium"), "🟡")
                    st.markdown(f"""
                    **{priority_color} {rec['topic_name']}**

                    {rec['reason']}
                    """)

                    if st.button("📚 Start Learning", key="rec_learn"):
                        st.session_state.page = "weaknesses"
                        st.rerun()
                else:
                    st.success(rec.get("reason", "Great job on all topics!"))

            # Recent quizzes
            st.subheader("📋 Recent Quizzes")
            history = get_quiz_history(db, user["id"], limit=5)
            for h in history:
                emoji = "✅" if h["percentage"] >= 75 else "🟡" if h["percentage"] >= 50 else "❌"
                st.markdown(
                    f"{emoji} **{h['quiz_type'].title()}** — {h['percentage']:.0f}%  \n"
                    f"<small>{h['created_at']}</small>",
                    unsafe_allow_html=True
                )

            # Improvement summary
            if stats["total_improvement"] > 0:
                st.subheader("🏆 Total Improvement")
                st.markdown(
                    f'<div class="improvement-positive">+{stats["total_improvement"]:.0f} points</div>',
                    unsafe_allow_html=True
                )
    finally:
        db.close()
