import streamlit as st
from dotenv import load_dotenv

from database import (
    create_database,
    get_unreviewed_count,
    verify_recruiter_login,
)

load_dotenv()
create_database()

st.set_page_config(
    page_title="HireFlow AI — ATS Portal",
    page_icon="🤖",
    layout="wide",
)

# ==========================================================
# SESSION STATE
# ==========================================================
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
if "user" not in st.session_state:
    st.session_state["user"] = None
if "show_login" not in st.session_state:
    st.session_state["show_login"] = False


# ==========================================================
# PUBLIC VIEW (FULL-SCREEN CAREERS OR RECRUITER LOGIN)
# ==========================================================
if not st.session_state["logged_in"]:
    # Hide sidebar completely for public visitors
    st.markdown("""
        <style>
            [data-testid="stSidebar"] { display: none; }
            [data-testid="stSidebarCollapsedControl"] { display: none; }
        </style>
    """, unsafe_allow_html=True)

    # Clean top bar
    if not st.session_state["show_login"]:
        top_l, top_r = st.columns([5, 1])
        with top_r:
            if st.button("🔐 Recruiter Login", use_container_width=True):
                st.session_state["show_login"] = True
                st.rerun()

        pg = st.navigation(
            [st.Page("pages/5_careers.py", title="Careers Portal", icon="🌐", default=True)],
            position="hidden",
        )
        pg.run()
        st.stop()

    # RECRUITER LOGIN SCREEN
    top_l, top_r = st.columns([1.2, 5])
    with top_l:
        if st.button("← Back to Careers", use_container_width=True):
            st.session_state["show_login"] = False
            st.rerun()

    col_l, col_mid, col_r = st.columns([1.2, 1.6, 1.2])
    with col_mid:
        st.write("")
        st.write("")
        st.markdown("## 🔐 Recruiter Login")
        st.caption("Sign in to access the HireFlow AI Recruiter Portal.")

        with st.container(border=True):
            with st.form("recruiter_login_form"):
                email = st.text_input("Email", placeholder="admin@hireflow.ai")
                password = st.text_input("Password", type="password", placeholder="Enter password")
                submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)

            if submitted:
                user = verify_recruiter_login(email, password)
                if user:
                    st.session_state["logged_in"] = True
                    st.session_state["user"] = user
                    st.session_state["show_login"] = False
                    st.rerun()
                else:
                    st.error("Invalid email or password.")
    st.stop()


# ==========================================================
# AUTHENTICATED RECRUITER NAVIGATION
# ==========================================================
unread_count = get_unreviewed_count()
dashboard_title = f"Dashboard ({unread_count} new)" if unread_count > 0 else "Dashboard"

with st.sidebar:
    user = st.session_state.get("user") or {}
    st.caption(f"Signed in as **{user.get('full_name', 'Recruiter')}**")
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state["logged_in"] = False
        st.session_state["user"] = None
        st.session_state["show_login"] = False
        st.rerun()
    st.divider()

pg = st.navigation([
    st.Page("pages/1_Recruiter_Dashboard.py", title=dashboard_title, icon="🏠", default=True),
    st.Page("pages/0_Jobs_Management.py", title="Jobs Management", icon="💼"),
    st.Page("screen_app.py", title="Screen Resume", icon="📄"),
    st.Page("pages/2_Interview_Scheduler.py", title="Interview Scheduler", icon="📅"),
    st.Page("pages/3_Email_Notification.py", title="Email Notification", icon="📧"),
    st.Page("pages/4_Analytics.py", title="Analytics", icon="📊"),
])
pg.run()
