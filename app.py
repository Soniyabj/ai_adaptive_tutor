"""
AI Adaptive Personal Tutor - Main Application Entry Point
"""
import streamlit as st
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.database import init_db, get_session
from seed_data import seed_all

# Initialize database on first run
@st.cache_resource
def initialize():
    init_db()
    seed_all()
    return True

initialize()

# Page config
st.set_page_config(
    page_title="AI Adaptive Tutor",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for modern UI
st.markdown("""
<style>
    /* Global styles */
    .stApp {
        font-family: 'Inter', 'Segoe UI', sans-serif;
    }

    /* Main header styling */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 16px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 8px 32px rgba(102, 126, 234, 0.3);
    }
    .main-header h1 { color: white; margin: 0; font-size: 2rem; }
    .main-header p { color: rgba(255,255,255,0.9); margin: 0.5rem 0 0 0; }

    /* Metric cards */
    .metric-card {
        background: white;
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 4px 16px rgba(0,0,0,0.08);
        border: 1px solid #f0f0f0;
        text-align: center;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 8px 24px rgba(0,0,0,0.12);
    }
    .metric-value {
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea, #764ba2);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-label {
        color: #6B7280;
        font-size: 0.9rem;
        margin-top: 0.5rem;
    }

    /* Status badges */
    .badge-strong {
        background: linear-gradient(135deg, #10B981, #059669);
        color: white; padding: 4px 12px; border-radius: 20px;
        font-size: 0.8rem; font-weight: 600; display: inline-block;
    }
    .badge-average {
        background: linear-gradient(135deg, #F59E0B, #D97706);
        color: white; padding: 4px 12px; border-radius: 20px;
        font-size: 0.8rem; font-weight: 600; display: inline-block;
    }
    .badge-weak {
        background: linear-gradient(135deg, #EF4444, #DC2626);
        color: white; padding: 4px 12px; border-radius: 20px;
        font-size: 0.8rem; font-weight: 600; display: inline-block;
    }

    /* Topic cards */
    .topic-card {
        background: white;
        border-radius: 12px;
        padding: 1.2rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 12px rgba(0,0,0,0.06);
        border-left: 4px solid;
        transition: transform 0.2s;
    }
    .topic-card:hover { transform: translateX(4px); }
    .topic-card.strong { border-left-color: #10B981; }
    .topic-card.average { border-left-color: #F59E0B; }
    .topic-card.weak { border-left-color: #EF4444; }

    /* Chat bubbles */
    .hint-bubble {
        background: linear-gradient(135deg, #EEF2FF, #E0E7FF);
        border-radius: 16px;
        padding: 1.2rem;
        margin: 0.8rem 0;
        border-left: 4px solid #667eea;
    }
    .student-bubble {
        background: #F3F4F6;
        border-radius: 16px;
        padding: 1.2rem;
        margin: 0.8rem 0;
        border-left: 4px solid #9CA3AF;
    }
    .evaluation-bubble {
        background: linear-gradient(135deg, #ECFDF5, #D1FAE5);
        border-radius: 16px;
        padding: 1.2rem;
        margin: 0.8rem 0;
        border-left: 4px solid #10B981;
    }

    /* Improvement indicator */
    .improvement-positive {
        color: #10B981; font-weight: 700; font-size: 1.2rem;
    }
    .improvement-negative {
        color: #EF4444; font-weight: 700; font-size: 1.2rem;
    }

    /* Auth forms */
    .auth-container {
        max-width: 480px;
        margin: 0 auto;
        background: white;
        border-radius: 20px;
        padding: 2.5rem;
        box-shadow: 0 8px 32px rgba(0,0,0,0.1);
    }

    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e1b4b 0%, #312e81 100%);
    }
    [data-testid="stSidebar"] * {
        color: white !important;
    }
    [data-testid="stSidebar"] .stButton > button {
        background: rgba(255,255,255,0.1);
        border: 1px solid rgba(255,255,255,0.2);
        color: white;
        border-radius: 10px;
        width: 100%;
        padding: 0.6rem 1rem;
        text-align: left;
        transition: background 0.2s;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        background: rgba(255,255,255,0.2);
    }

    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


def main():
    """Main application logic."""
    # Initialize session state
    if "user" not in st.session_state:
        st.session_state.user = None
    if "page" not in st.session_state:
        st.session_state.page = "dashboard"

    # Show auth or main app
    if st.session_state.user is None:
        show_auth()
    else:
        show_main_app()


def show_auth():
    """Show login/register pages."""
    st.markdown('<div class="main-header"><h1>🎓 AI Adaptive Personal Tutor</h1>'
                '<p>Intelligent Learning • Weakness Detection • Guided Tutoring</p></div>',
                unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🔐 Login", "📝 Register"])

    with tab1:
        with st.form("login_form"):
            st.subheader("Welcome Back!")
            email = st.text_input("Email", placeholder="demo@student.com")
            password = st.text_input("Password", type="password", placeholder="demo123")
            submitted = st.form_submit_button("Login", use_container_width=True)

            if submitted:
                from backend.auth import login_user
                db = get_session()
                try:
                    result = login_user(db, email, password)
                    if result["success"]:
                        st.session_state.user = result["user"]
                        st.success(result["message"])
                        st.rerun()
                    else:
                        st.error(result["message"])
                finally:
                    db.close()

        st.info("**Demo Account:** demo@student.com / demo123")

    with tab2:
        with st.form("register_form"):
            st.subheader("Create Account")
            name = st.text_input("Full Name", placeholder="Enter your name")
            email = st.text_input("Email", placeholder="student@example.com", key="reg_email")
            password = st.text_input("Password", type="password", placeholder="Min 6 characters", key="reg_pwd")
            col1, col2 = st.columns(2)
            with col1:
                course = st.text_input("Course", placeholder="e.g., Computer Science")
            with col2:
                semester = st.text_input("Semester", placeholder="e.g., 6th")
            submitted = st.form_submit_button("Create Account", use_container_width=True)

            if submitted:
                from backend.auth import register_user
                db = get_session()
                try:
                    result = register_user(db, name, email, password, course, semester)
                    if result["success"]:
                        st.success(result["message"] + " Please login.")
                    else:
                        st.error(result["message"])
                finally:
                    db.close()


def show_main_app():
    """Show the main application with sidebar navigation."""
    user = st.session_state.user

    # Sidebar navigation
    with st.sidebar:
        st.markdown(f"### 🎓 AI Adaptive Tutor")
        st.markdown(f"**Welcome, {user['name']}!**")
        st.markdown("---")

        nav_items = {
            "dashboard": "📊 Dashboard",
            "diagnostic_test": "📝 Diagnostic Test",
            "weaknesses": "🔍 My Weaknesses",
            "remedial_learning": "📚 Remedial Learning",
            "ask_ai": "🤖 Ask AI",
            "practice": "💪 Practice",
            "progress": "📈 Progress",
            "study_materials": "📄 Study Materials",
            "profile": "👤 Profile",
            "settings": "⚙️ Settings",
        }

        for key, label in nav_items.items():
            if st.button(label, key=f"nav_{key}", use_container_width=True):
                st.session_state.page = key
                st.rerun()

        st.markdown("---")
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.user = None
            st.session_state.page = "dashboard"
            # Clear all session state
            for key in list(st.session_state.keys()):
                if key not in ["user", "page"]:
                    del st.session_state[key]
            st.rerun()

    # Page routing
    page = st.session_state.page

    if page == "dashboard":
        from pages.dashboard import show_dashboard
        show_dashboard()
    elif page == "diagnostic_test":
        from pages.diagnostic_test import show_diagnostic_test
        show_diagnostic_test()
    elif page == "weaknesses":
        from pages.weaknesses import show_weaknesses
        show_weaknesses()
    elif page == "remedial_learning":
        from pages.remedial_learning import show_remedial_learning
        show_remedial_learning()
    elif page == "ask_ai":
        from pages.ask_ai import show_ask_ai
        show_ask_ai()
    elif page == "practice":
        from pages.practice import show_practice
        show_practice()
    elif page == "progress":
        from pages.progress import show_progress
        show_progress()
    elif page == "study_materials":
        from pages.study_materials import show_study_materials
        show_study_materials()
    elif page == "profile":
        from pages.profile import show_profile
        show_profile()
    elif page == "settings":
        from pages.settings import show_settings
        show_settings()
    else:
        from pages.dashboard import show_dashboard
        show_dashboard()


if __name__ == "__main__":
    main()
