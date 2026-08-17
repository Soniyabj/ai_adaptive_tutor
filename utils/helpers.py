"""
Helper utilities.
"""
import streamlit as st


def get_status_color(status: str) -> str:
    """Get color for topic status."""
    colors = {
        "strong": "#10B981",
        "average": "#F59E0B",
        "weak": "#EF4444",
        "unknown": "#6B7280"
    }
    return colors.get(status, "#6B7280")


def get_status_emoji(status: str) -> str:
    """Get emoji for topic status."""
    emojis = {
        "strong": "🟢",
        "average": "🟡",
        "weak": "🔴",
        "unknown": "⚪"
    }
    return emojis.get(status, "⚪")


def get_status_label(status: str) -> str:
    """Get human-readable label for topic status."""
    labels = {
        "strong": "Strong",
        "average": "Average",
        "weak": "Needs Attention",
        "unknown": "Not Assessed"
    }
    return labels.get(status, "Unknown")


def format_percentage(value: float) -> str:
    """Format a percentage value."""
    return f"{value:.1f}%"


def get_difficulty_label(difficulty: str) -> str:
    """Get formatted difficulty label."""
    labels = {
        "easy": "🟢 Easy",
        "medium": "🟡 Medium",
        "hard": "🔴 Hard"
    }
    return labels.get(difficulty, difficulty)


def require_auth():
    """Check if user is authenticated, redirect to login if not."""
    if "user" not in st.session_state or not st.session_state.user:
        st.warning("Please log in to access this page.")
        st.stop()
    return st.session_state.user
