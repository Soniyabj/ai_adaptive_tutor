"""
Profile page: view and edit student profile.
"""
import streamlit as st
from backend.database import get_session
from backend.auth import update_profile, change_password
from utils.helpers import require_auth


def show_profile():
    user = require_auth()
    db = get_session()
    try:
        st.markdown('<div class="main-header"><h1>👤 My Profile</h1>'
                    '<p>Manage your account information</p></div>',
                    unsafe_allow_html=True)

        tab1, tab2 = st.tabs(["📋 Profile Info", "🔒 Change Password"])

        with tab1:
            st.subheader("Personal Information")
            with st.form("profile_form"):
                name = st.text_input("Full Name", value=user.get("name", ""))
                st.text_input("Email", value=user.get("email", ""), disabled=True,
                              help="Email cannot be changed")
                col1, col2 = st.columns(2)
                with col1:
                    course = st.text_input("Course", value=user.get("course", ""))
                with col2:
                    semester = st.text_input("Semester", value=user.get("semester", ""))
                language = st.selectbox(
                    "Preferred Language",
                    ["English", "Hindi", "Kannada"],
                    index=["English", "Hindi", "Kannada"].index(
                        user.get("preferred_language", "English")
                    )
                )
                if st.form_submit_button("💾 Save Changes", use_container_width=True):
                    result = update_profile(
                        db, user["id"],
                        name=name, course=course,
                        semester=semester, preferred_language=language
                    )
                    if result["success"]:
                        st.session_state.user["name"] = name
                        st.session_state.user["course"] = course
                        st.session_state.user["semester"] = semester
                        st.session_state.user["preferred_language"] = language
                        st.success(result["message"])
                    else:
                        st.error(result["message"])

        with tab2:
            st.subheader("Change Password")
            with st.form("password_form"):
                old_password = st.text_input("Current Password", type="password")
                new_password = st.text_input("New Password", type="password",
                                             help="Minimum 6 characters")
                confirm_password = st.text_input("Confirm New Password", type="password")
                if st.form_submit_button("🔒 Change Password", use_container_width=True):
                    if new_password != confirm_password:
                        st.error("New passwords don't match.")
                    else:
                        result = change_password(db, user["id"], old_password, new_password)
                        if result["success"]:
                            st.success(result["message"])
                        else:
                            st.error(result["message"])

    finally:
        db.close()
