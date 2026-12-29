import urllib.parse
import streamlit as st

from database import get_all_interviews
from utils.email_sender import generate_interview_email
from utils.ui_theme import apply_modern_ui

apply_modern_ui("Generate and open ready-to-send interview invitation emails.")

st.title("📧 Interview Email Generator")
st.caption("Generate ready-to-send interview invitation emails automatically from scheduled interviews.")

st.divider()

interviews = get_all_interviews()

if not interviews:
    st.warning("No interviews scheduled yet. Go to **Interview Scheduler** first.")
    st.stop()

options = {}
for iv in interviews:
    name = iv.get("candidate_name") or f"Candidate #{iv.get('candidate_id')}"
    job_title = iv.get("job_title") or "Unassigned"
    label = f"{name} — {job_title} ({iv.get('interview_date')} at {iv.get('interview_time')})"
    options[label] = iv

selected_label = st.selectbox("Select Scheduled Interview", list(options.keys()))
iv = options[selected_label]

# Auto-filled summary card
with st.container(border=True):
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(f"**Candidate**\n\n{iv.get('candidate_name') or 'N/A'}")
    c2.markdown(f"**Email**\n\n{iv.get('candidate_email') or 'N/A'}")
    c3.markdown(f"**Job Position**\n\n{iv.get('job_title') or 'Unassigned'}")
    c4.markdown(f"**Date & Time**\n\n{iv.get('interview_date')} • {iv.get('interview_time')}")

name_override = st.text_input(
    "Candidate Name (auto-filled — edit if needed)",
    value=iv.get("candidate_name") or "",
)

if st.button("✉️ Generate Email", type="primary", use_container_width=True):
    subject, body = generate_interview_email(
        name_override,
        iv.get("interview_date"),
        iv.get("interview_time"),
        iv.get("interviewer") or "Hiring Team",
        iv.get("mode") or "Online",
        iv.get("meeting_link") or "",
        job_title=iv.get("job_title") or "the Open Position",
    )

    st.divider()
    if iv.get("candidate_email"):
        st.markdown("**To:**")
        st.code(iv["candidate_email"])

    st.markdown("**Subject:**")
    st.code(subject)

    st.markdown("**Email Body:**")
    st.text_area("Email Content", body, height=340, label_visibility="collapsed")

    col_dl, col_mail = st.columns(2)

    with col_dl:
        st.download_button(
            "⬇️ Download Email (.txt)",
            data=f"To: {iv.get('candidate_email', '')}\nSubject: {subject}\n\n{body}",
            file_name=f"interview_invite_{name_override.replace(' ', '_')}.txt",
            use_container_width=True,
        )

    with col_mail:
        to_email = iv.get("candidate_email") or ""
        gmail_params = urllib.parse.urlencode(
            {
                "view": "cm",
                "fs": "1",
                "to": to_email,
                "su": subject,
                "body": body,
            },
            quote_via=urllib.parse.quote,
        )
        gmail_url = f"https://mail.google.com/mail/?{gmail_params}"

        st.link_button(
            "📨 Open in Gmail (Ready to Send)",
            url=gmail_url,
            use_container_width=True,
            type="primary",
        )
