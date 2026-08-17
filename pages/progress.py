"""
Progress page: detailed charts, improvement tracking, quiz history, and recommendations.
"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from backend.database import get_session
from backend.models import Subject
from backend.performance import (get_overall_stats, get_topic_performance_data,
                                  get_quiz_history, get_improvement_data,
                                  get_topic_progress_over_time)
from backend.recommendations import get_next_recommendation, get_all_recommendations
from ai.gemini_client import is_gemini_available
from utils.helpers import require_auth, get_status_color, get_status_emoji


def show_progress():
    user = require_auth()
    db = get_session()
    try:
        st.markdown('<div class="main-header"><h1>📈 Learning Progress</h1>'
                    '<p>Track your improvement journey over time</p></div>',
                    unsafe_allow_html=True)

        stats = get_overall_stats(db, user["id"])

        if stats["total_quizzes"] == 0:
            st.info("📊 No progress data yet. Take a Diagnostic Test to start tracking your learning!")
            if st.button("📝 Take Diagnostic Test", type="primary"):
                st.session_state.page = "diagnostic_test"
                st.rerun()
            return

        # Top metrics
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f'<div class="metric-card"><div class="metric-value">{stats["average_score"]:.0f}%</div>'
                        '<div class="metric-label">Average Score</div></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="metric-card"><div class="metric-value">{stats["total_quizzes"]}</div>'
                        '<div class="metric-label">Quizzes Completed</div></div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="metric-card"><div class="metric-value">{stats["total_questions_answered"]}</div>'
                        '<div class="metric-label">Questions Answered</div></div>', unsafe_allow_html=True)
        with c4:
            impr_color = "#10B981" if stats["total_improvement"] >= 0 else "#EF4444"
            sign = "+" if stats["total_improvement"] >= 0 else ""
            st.markdown(f'<div class="metric-card"><div class="metric-value" '
                        f'style="color:{impr_color};-webkit-text-fill-color:{impr_color}">'
                        f'{sign}{stats["total_improvement"]:.0f} pts</div>'
                        '<div class="metric-label">Total Improvement</div></div>', unsafe_allow_html=True)

        st.markdown("---")

        subjects = db.query(Subject).all()
        if not subjects:
            return
        subject = subjects[0]

        tabs = st.tabs(["📊 Topic Performance", "📈 Improvement", "📋 Quiz History", "🎯 Recommendations"])

        # ── Tab 1: Topic Performance ──
        with tabs[0]:
            perf_data = get_topic_performance_data(db, user["id"], subject.id)

            if perf_data:
                # Radar chart
                topics = [p["topic_name"] for p in perf_data]
                scores = [p["latest_score"] for p in perf_data]

                fig_radar = go.Figure(data=go.Scatterpolar(
                    r=scores + [scores[0]],
                    theta=topics + [topics[0]],
                    fill='toself',
                    fillcolor='rgba(102, 126, 234, 0.2)',
                    line=dict(color='#667eea', width=2),
                    marker=dict(size=6)
                ))
                fig_radar.update_layout(
                    polar=dict(radialaxis=dict(range=[0, 100])),
                    height=450,
                    margin=dict(t=40, b=40),
                    title="Topic Performance Radar"
                )
                st.plotly_chart(fig_radar, use_container_width=True)

                # Progress bars
                st.subheader("Topic Scores")
                for p in sorted(perf_data, key=lambda x: x["latest_score"], reverse=True):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        emoji = get_status_emoji(p["status"])
                        st.markdown(f"**{emoji} {p['topic_name']}**")
                        color = get_status_color(p["status"])
                        progress_val = min(p["latest_score"] / 100, 1.0)
                        st.progress(progress_val)
                    with col2:
                        st.markdown(f"**{p['latest_score']:.0f}%**")
                        st.caption(f"Avg: {p['average_score']:.0f}%")

        # ── Tab 2: Improvement ──
        with tabs[1]:
            improvement_data = get_improvement_data(db, user["id"])

            if improvement_data:
                # Before/After comparison chart
                topics_impr = [d["topic_name"] for d in improvement_data]
                before_scores = [d["before_score"] for d in improvement_data]
                after_scores = [d["after_score"] for d in improvement_data]
                improvements = [d["improvement"] for d in improvement_data]

                fig_impr = go.Figure()
                fig_impr.add_trace(go.Bar(
                    name='Before',
                    x=topics_impr,
                    y=before_scores,
                    marker_color='#F3F4F6',
                    marker_line_color='#9CA3AF',
                    marker_line_width=1
                ))
                fig_impr.add_trace(go.Bar(
                    name='After',
                    x=topics_impr,
                    y=after_scores,
                    marker_color='#667eea'
                ))
                fig_impr.update_layout(
                    barmode='group',
                    yaxis_title="Score (%)",
                    yaxis_range=[0, 110],
                    height=400,
                    margin=dict(t=20),
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_impr, use_container_width=True)

                # Individual improvement cards
                st.subheader("📊 Topic Improvement Details")
                for d in improvement_data:
                    impr = d["improvement"]
                    color = "#10B981" if impr > 0 else "#EF4444" if impr < 0 else "#6B7280"
                    sign = "+" if impr >= 0 else ""
                    completed = "✅" if d.get("completed") else ""
                    st.markdown(f"""
                    <div style="background:white;border-radius:12px;padding:1.2rem;
                                margin-bottom:0.8rem;box-shadow:0 2px 8px rgba(0,0,0,0.06);
                                display:flex;justify-content:space-between;align-items:center">
                        <div>
                            <strong>{completed} {d['topic_name']}</strong><br>
                            <span style="color:#6B7280">Before: {d['before_score']:.0f}% → After: {d['after_score']:.0f}%</span>
                        </div>
                        <div style="font-size:1.5rem;font-weight:700;color:{color}">{sign}{impr:.0f} pts</div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("Complete a Re-Test after remedial learning to see your improvement here!")
                if st.button("🔄 Go to Re-Test"):
                    st.session_state.page = "practice"
                    st.session_state.practice_mode = "retest"
                    st.rerun()

            # Topic progress over time - pick one topic
            st.subheader("📉 Score Progression Over Time")
            perf_data = get_topic_performance_data(db, user["id"], subject.id)
            if perf_data:
                topic_select = st.selectbox(
                    "Select Topic",
                    [p["topic_name"] for p in perf_data],
                    key="progress_topic_select"
                )
                sel_topic = next((p for p in perf_data if p["topic_name"] == topic_select), None)
                if sel_topic:
                    progress = get_topic_progress_over_time(db, user["id"], sel_topic["topic_id"])
                    if progress:
                        fig_prog = go.Figure(data=go.Scatter(
                            x=[p["date"] for p in progress],
                            y=[p["percentage"] for p in progress],
                            mode='lines+markers',
                            marker=dict(size=10, color='#667eea'),
                            line=dict(color='#667eea', width=3),
                            text=[f"{p['quiz_type'].title()}: {p['percentage']:.0f}%" for p in progress],
                            hovertemplate='%{text}<br>Date: %{x}<extra></extra>'
                        ))
                        fig_prog.add_hline(y=75, line_dash="dash", line_color="#10B981",
                                           annotation_text="Strong (75%)")
                        fig_prog.add_hline(y=50, line_dash="dash", line_color="#F59E0B",
                                           annotation_text="Average (50%)")
                        fig_prog.update_layout(
                            yaxis_title="Score (%)",
                            yaxis_range=[0, 110],
                            height=350,
                            margin=dict(t=20),
                            plot_bgcolor='rgba(0,0,0,0)',
                            paper_bgcolor='rgba(0,0,0,0)'
                        )
                        st.plotly_chart(fig_prog, use_container_width=True)

        # ── Tab 3: Quiz History ──
        with tabs[2]:
            history = get_quiz_history(db, user["id"], limit=20)
            if history:
                for h in history:
                    emoji = "✅" if h["percentage"] >= 75 else "🟡" if h["percentage"] >= 50 else "❌"
                    col1, col2, col3 = st.columns([3, 1, 1])
                    with col1:
                        st.markdown(f"{emoji} **{h['quiz_type'].title()}** — {h['subject']}")
                        st.caption(h["created_at"])
                    with col2:
                        st.markdown(f"**{h['percentage']:.0f}%**")
                    with col3:
                        st.caption(f"{h['score']}/{h['total_questions']}")
                    st.markdown("---")
            else:
                st.info("No quiz history yet.")

        # ── Tab 4: Recommendations ──
        with tabs[3]:
            recs = get_all_recommendations(db, user["id"], subject.id)
            if recs:
                for i, rec in enumerate(recs):
                    priority_emoji = {"weak": "🔴", "average": "🟡", "unattempted": "⚪"}.get(rec["status"], "🔵")
                    st.markdown(f"""
                    <div style="background:white;border-radius:12px;padding:1.2rem;
                                margin-bottom:0.8rem;box-shadow:0 2px 8px rgba(0,0,0,0.06);
                                border-left:4px solid {'#EF4444' if rec['status']=='weak' else '#F59E0B' if rec['status']=='average' else '#9CA3AF'}">
                        <strong>#{i+1} {priority_emoji} {rec['topic_name']}</strong><br>
                        <span style="color:#6B7280">Status: {rec['status'].title()} | Score: {rec['score']:.0f}%</span>
                    </div>
                    """, unsafe_allow_html=True)

                # AI recommendation
                if is_gemini_available():
                    ai_rec_key = "ai_recommendation"
                    if ai_rec_key not in st.session_state:
                        with st.spinner("Getting AI recommendations..."):
                            from ai.prompts import next_topic_recommendation_prompt
                            from ai.gemini_client import generate_content
                            perf = get_topic_performance_data(db, user["id"], subject.id)
                            if perf:
                                prompt = next_topic_recommendation_prompt(
                                    current_topic="your most recent topic",
                                    performance_data=perf
                                )
                                result = generate_content(prompt)
                                if result["success"]:
                                    st.session_state[ai_rec_key] = result["content"]

                    ai_rec = st.session_state.get(ai_rec_key)
                    if ai_rec:
                        st.markdown("---")
                        st.subheader("🤖 AI Study Strategy")
                        st.markdown(f"""
                        <div class="hint-bubble">{ai_rec}</div>
                        """, unsafe_allow_html=True)
            else:
                st.success("🎉 All topics are performing well!")

    finally:
        db.close()
