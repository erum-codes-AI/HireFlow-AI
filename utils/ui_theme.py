# utils/ui_theme.py
import streamlit as st

def apply_modern_ui(page_description=""):
    st.markdown("""
    <style>
        /* Modern Sidebar Styling */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
        }
        [data-testid="stSidebar"] * {
            color: #e2e8f0 !important;
        }
        [data-testid="stSidebarNav"] a {
            border-radius: 8px;
            margin: 2px 6px;
            padding: 6px 10px;
            transition: background 0.2s ease;
        }
        [data-testid="stSidebarNav"] a:hover {
            background: rgba(255, 255, 255, 0.1) !important;
        }
        [data-testid="stSidebarNav"] a[aria-current="page"] {
            background: #2563eb !important;
            color: #ffffff !important;
            font-weight: 600;
        }
        /* Clean Card Polish */
        div[data-testid="stMetric"] {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            padding: 12px 16px;
            border-radius: 12px;
        }
        [data-testid="stSidebar"] button {
            background-color: rgba(255, 255, 255, 0.12) !important;
            border: 1px solid rgba(255, 255, 255, 0.25) !important;
            color: #ffffff !important;
            border-radius: 8px;
        }
        [data-testid="stSidebar"] button:hover {
            background-color: #ef4444 !important;
            border-color: #ef4444 !important;
            color: #ffffff !important;
        }
    </style>
    """, unsafe_allow_html=True)

    with st.sidebar:
        st.markdown("## 🤖 HireFlow AI")
        st.caption("Smart AI Hiring & ATS Portal")
        if page_description:
            st.info(page_description)
        st.divider()
