"""
Settings page: app preferences and API status.
"""
import streamlit as st
from ai.gemini_client import is_gemini_available
from utils.helpers import require_auth
import os


def show_settings():
    user = require_auth()

    st.markdown('<div class="main-header"><h1>⚙️ Settings</h1>'
                '<p>Application configuration and preferences</p></div>',
                unsafe_allow_html=True)

    # API status
    st.subheader("🔑 API Configuration")
    api_available = is_gemini_available()
    
    if api_available:
        st.success("✅ **Gemini API** is configured and active.")
    else:
        st.warning("⚠️ **Gemini API** is currently not configured or invalid.")

    with st.expander("⚙️ Configure / Update Gemini API Key", expanded=not api_available):
        current_env_key = os.getenv("GEMINI_API_KEY", "")
        masked_key = (current_env_key[:4] + "..." + current_env_key[-4:]) if len(current_env_key) > 8 else ""
        if masked_key:
            st.caption(f"Current key in environment: `{masked_key}`")

        input_key = st.text_input("Enter Gemini API Key", type="password", placeholder="AIzaSy...", key="settings_api_key")
        col_k1, col_k2 = st.columns([1, 1])
        with col_k1:
            if st.button("💾 Save & Test API Key", type="primary", use_container_width=True):
                if input_key.strip():
                    from ai.gemini_client import set_api_key
                    ok = set_api_key(input_key.strip())
                    if ok:
                        # Optionally persist to .env
                        try:
                            env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
                            with open(env_path, "w", encoding="utf-8") as f:
                                f.write(f"GEMINI_API_KEY={input_key.strip()}\n")
                        except Exception as e:
                            pass
                        st.success("🎉 Gemini API Key successfully configured and tested!")
                        st.rerun()
                    else:
                        st.error("❌ Failed to initialize Gemini with this API key. Please check the key.")
                else:
                    st.error("Please enter a valid API key.")
        with col_k2:
            st.markdown("[Get Free API Key from Google AI Studio](https://aistudio.google.com/app/apikey)")

    st.markdown("---")

    # AI features status
    st.subheader("🤖 Feature Status")
    features = [
        ("✅", "Authentication & Registration"),
        ("✅", "Diagnostic Quiz (Database Questions)"),
        ("✅", "Topic Performance Tracking"),
        ("✅", "Weakness Detection (Rule-based)"),
        ("✅", "Progress Charts"),
        ("✅", "PDF Upload"),
        ("✅", "RAG Pipeline (FAISS)"),
        ("✅" if is_gemini_available() else "❌", "Remedial Learning Content (AI)"),
        ("✅" if is_gemini_available() else "❌", "Guided Tutor Mode (AI)"),
        ("✅" if is_gemini_available() else "❌", "Weak Concept Analysis (AI)"),
        ("✅" if is_gemini_available() else "❌", "AI Question Generation"),
        ("✅" if is_gemini_available() else "❌", "Multilingual Support"),
    ]
    for icon, feature in features:
        st.markdown(f"{icon} {feature}")

    st.markdown("---")

    # Data management
    st.subheader("🗄️ Data Management")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🗑️ Clear AI Session Cache", use_container_width=True):
            keys_to_clear = [k for k in st.session_state.keys()
                            if k.startswith("concepts_") or k.startswith("remedial_")]
            for k in keys_to_clear:
                del st.session_state[k]
            st.success(f"Cleared {len(keys_to_clear)} cached items.")
    with col2:
        if st.button("🔄 Reset Guided Session", use_container_width=True):
            for k in ["guided_session", "guided_doubt_id"]:
                if k in st.session_state:
                    del st.session_state[k]
            st.success("Guided session reset.")

    st.markdown("---")
    st.subheader("ℹ️ About")
    st.markdown("""
    **AI Adaptive Personal Tutor** v1.0

    *Assess → Detect → Teach → Guide → Practice → Retest → Measure → Adapt → Repeat*

    Built with:
    - **Frontend**: Streamlit
    - **AI**: Google Gemini 1.5 Flash
    - **Database**: SQLite + SQLAlchemy
    - **RAG**: FAISS + TF-IDF Embeddings
    - **ML**: Scikit-learn (rule-based baseline)
    - **PDF**: PyPDF2
    - **Charts**: Plotly
    """)
