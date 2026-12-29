import os
import json
import shutil
import logging
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv

from utils.pdf_parser import extract_pdf_text
from utils.docx_parser import extract_docx_text
from utils.resume_parser import parse_resume
from utils.jd_matcher import match_resume_with_jd
from utils.ui_theme import apply_modern_ui

from database import (
    create_database,
    save_candidate,
    get_all_jobs,
    update_candidate_status,
)

# ==========================================================
# INITIAL SETUP
# ==========================================================

load_dotenv()

logging.basicConfig(
    filename="application.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

os.makedirs("uploads", exist_ok=True)
os.makedirs("uploads/resumes", exist_ok=True)
os.makedirs("uploads/job_descriptions", exist_ok=True)

create_database()

apply_modern_ui("Upload a resume, select a job, and run AI screening.")

# ==========================================================
# CUSTOM UI POLISH (LIGHT CSS)
# ==========================================================

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    .skill-pill {
        display: inline-block;
        padding: 0.25rem 0.65rem;
        margin: 0.2rem 0.2rem 0.2rem 0;
        border-radius: 999px;
        font-size: 0.85rem;
        font-weight: 500;
    }
    .pill-blue {
        background-color: #DBEAFE;
        color: #1E40AF;
    }
    .pill-green {
        background-color: #DCFCE7;
        color: #166534;
    }
    .pill-red {
        background-color: #FEE2E2;
        color: #991B1B;
    }
    .pill-gray {
        background-color: #F1F5F9;
        color: #334155;
    }
    .status-banner {
        padding: 0.9rem 1.2rem;
        border-radius: 0.6rem;
        font-weight: 600;
        margin-bottom: 0.75rem;
    }
    .status-shortlist {
        background-color: #DCFCE7;
        color: #166534;
        border: 1px solid #86EFAC;
    }
    .status-review {
        background-color: #FEF9C3;
        color: #854D0E;
        border: 1px solid #FDE047;
    }
    .status-reject {
        background-color: #FEE2E2;
        color: #991B1B;
        border: 1px solid #FCA5A5;
    }
    </style>
    """,
    unsafe_allow_html=True
)


def render_pills(items, css_class="pill-blue", empty_text="Not Available"):
    if not items:
        st.caption(empty_text)
        return
    html = "".join(
        f'<span class="skill-pill {css_class}">{item}</span>'
        for item in items
    )
    st.markdown(html, unsafe_allow_html=True)


# ==========================================================
# SESSION STATE
# ==========================================================

DEFAULTS = {
    "candidate": None,
    "resume_text": "",
    "jd_text": "",
    "match_result": None,
    "analysis_complete": False,
    "resume_uploaded": False,
    "jd_uploaded": False,
    "last_resume_name": "",
    "last_jd_text": "",
    "resume_path": None,
    "jd_path": None,
    "is_analyzing": False,
    "selected_job_id": None,
    "last_screened_id": None,
    "manual_status_override": None,
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ==========================================================
# SIDEBAR
# ==========================================================

with st.sidebar:
    st.metric(
        "Resume",
        "Uploaded" if st.session_state.resume_uploaded else "Waiting"
    )
    st.metric(
        "Job Description",
        "Ready" if st.session_state.jd_uploaded else "Waiting"
    )
    st.metric(
        "Analysis",
        "Completed" if st.session_state.analysis_complete else "Pending"
    )

    st.divider()

    if st.button("♻ Reset Screening", use_container_width=True):
        for key in DEFAULTS:
            st.session_state[key] = DEFAULTS[key]

        shutil.rmtree("uploads/resumes", ignore_errors=True)
        shutil.rmtree("uploads/job_descriptions", ignore_errors=True)
        os.makedirs("uploads/resumes", exist_ok=True)
        os.makedirs("uploads/job_descriptions", exist_ok=True)

        st.rerun()

# ==========================================================
# HEADER
# ==========================================================

st.title("📄 AI Resume Screening")
st.caption("Upload a candidate resume and job description to generate a structured profile and match score.")

# ==========================================================
# FILE UPLOAD (COLLAPSES AUTOMATICALLY AFTER ANALYSIS)
# ==========================================================

resume_path = None
jd_path = None

with st.expander(
    "📎 Upload Resume & Job Description",
    expanded=not st.session_state.analysis_complete
):
    left, right = st.columns(2)

    with left:
        st.subheader("Candidate Resume")
        resume_file = st.file_uploader(
            "Upload Resume (PDF or DOCX)",
            type=["pdf", "docx"]
        )

    with right:
        st.subheader("Job Description")
        jd_option = st.radio(
            "Input Method",
            ["Select Existing Job", "Paste Text", "Upload File"],
            horizontal=True
        )

        jd_file = None
        jd_text_input = ""
        selected_job_id = None

        if jd_option == "Select Existing Job":
            all_jobs = get_all_jobs()
            open_jobs = [j for j in all_jobs if j[4] == "Open"]

            if not open_jobs:
                st.info("No open jobs saved yet. Add one in the **Jobs Management** tab, or use Paste Text / Upload File.")
            else:
                job_options = {
                    f"{j[1]}" + (f" ({j[2]})" if j[2] else ""): j
                    for j in open_jobs
                }
                chosen_label = st.selectbox("Choose a Saved Job", list(job_options.keys()))
                chosen_job = job_options[chosen_label]
                selected_job_id = chosen_job[0]
                jd_text_input = chosen_job[3]
                st.session_state.selected_job_id = selected_job_id
                with st.expander("Preview Selected Job Description"):
                    st.write(jd_text_input)

        elif jd_option == "Upload File":
            st.session_state.selected_job_id = None
            jd_file = st.file_uploader(
                "Upload Job Description (PDF, DOCX, or TXT)",
                type=["pdf", "docx", "txt"]
            )
        else:
            st.session_state.selected_job_id = None
            jd_text_input = st.text_area(
                "Paste Job Description",
                height=180,
                placeholder="Paste complete Job Description here..."
            )

# ==========================================================
# SAVE FILES (ONLY RESET WHEN A NEW FILE/JD IS PROVIDED)
# ==========================================================

if resume_file:
    file_key = f"{resume_file.name}_{resume_file.size}"
    if file_key != st.session_state.last_resume_name:
        st.session_state.analysis_complete = False
        st.session_state.match_result = None
        st.session_state.candidate = None
        st.session_state.last_screened_id = None
        st.session_state.manual_status_override = None
        st.session_state.last_resume_name = file_key

        filename = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + resume_file.name
        resume_path = os.path.join("uploads/resumes", filename)

        with open(resume_path, "wb") as file:
            file.write(resume_file.getbuffer())

        st.session_state.resume_path = resume_path
        st.session_state.resume_uploaded = True
    else:
        resume_path = st.session_state.resume_path

if jd_option == "Upload File":
    if jd_file:
        jd_key = f"{jd_file.name}_{jd_file.size}"
        if jd_key != st.session_state.last_jd_text:
            st.session_state.analysis_complete = False
            st.session_state.match_result = None
            st.session_state.candidate = None
            st.session_state.last_screened_id = None
            st.session_state.manual_status_override = None
            st.session_state.last_jd_text = jd_key

            filename = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + jd_file.name
            jd_path = os.path.join("uploads/job_descriptions", filename)

            with open(jd_path, "wb") as file:
                file.write(jd_file.getbuffer())

            st.session_state.jd_path = jd_path
            st.session_state.jd_uploaded = True
        else:
            jd_path = st.session_state.jd_path
else:
    if jd_text_input.strip():
        if jd_text_input.strip() != st.session_state.last_jd_text:
            st.session_state.analysis_complete = False
            st.session_state.match_result = None
            st.session_state.candidate = None
            st.session_state.last_screened_id = None
            st.session_state.manual_status_override = None
            st.session_state.last_jd_text = jd_text_input.strip()

        st.session_state.jd_text = jd_text_input
        st.session_state.jd_uploaded = True

# ==========================================================
# ANALYZE CANDIDATE
# ==========================================================

ready = st.session_state.resume_uploaded and st.session_state.jd_uploaded

def start_analysis():
    st.session_state.is_analyzing = True

if ready and not st.session_state.analysis_complete:
    st.success("✅ Resume and Job Description are ready for analysis.")

    st.button(
        "⏳ Analyzing..." if st.session_state.is_analyzing else "🚀 Analyze Candidate",
        use_container_width=True,
        type="primary",
        disabled=st.session_state.is_analyzing,
        on_click=start_analysis,
    )

    if st.session_state.is_analyzing:
        progress = st.progress(0)

        try:
            # STEP 1: EXTRACT RESUME
            with st.spinner("📄 Extracting resume text..."):
                if resume_path.endswith(".pdf"):
                    resume_text = extract_pdf_text(resume_path)
                else:
                    resume_text = extract_docx_text(resume_path)
                st.session_state.resume_text = resume_text
                progress.progress(20)
                logging.info("Resume extracted")

            # STEP 2: EXTRACT JOB DESCRIPTION
            with st.spinner("📋 Reading job description..."):
                if jd_option == "Upload File":
                    if jd_path.endswith(".pdf"):
                        jd_text = extract_pdf_text(jd_path)
                    elif jd_path.endswith(".docx"):
                        jd_text = extract_docx_text(jd_path)
                    else:
                        with open(jd_path, "r", encoding="utf-8") as file:
                            jd_text = file.read()
                else:
                    jd_text = jd_text_input
                st.session_state.jd_text = jd_text
                progress.progress(40)
                logging.info("JD extracted")

            # STEP 3: RESUME PARSING (UNCHANGED AI)
            with st.spinner("🤖 Parsing candidate details..."):
                candidate = parse_resume(st.session_state.resume_text)
                if not candidate:
                    st.error("Resume Parser returned empty result.")
                    st.stop()
                st.session_state.candidate = candidate
                progress.progress(65)
                logging.info("Resume Parsed")

            # STEP 4: AI JD MATCHING (UNCHANGED AI)
            with st.spinner("🎯 Matching resume against job description..."):
                match_result = match_resume_with_jd(
                    st.session_state.resume_text,
                    st.session_state.jd_text
                )
                if not match_result:
                    st.error("JD Matcher returned empty result.")
                    st.stop()
                st.session_state.match_result = match_result
                progress.progress(90)
                logging.info("JD Matching Complete")

            # STEP 5: SAVE TO DATABASE & CAPTURE ID
            with st.spinner("Saving result to database..."):
                new_id = save_candidate(
                    st.session_state.candidate,
                    st.session_state.match_result,
                    resume_path,
                    job_id=st.session_state.selected_job_id
                )
                st.session_state.last_screened_id = new_id
                st.session_state.manual_status_override = None
                logging.info(f"Candidate Saved (ID: {new_id})")

            progress.progress(100)
            st.session_state.analysis_complete = True

        except Exception as e:
            logging.error(str(e))
            st.error(f"Error during analysis: {e}")

        finally:
            st.session_state.is_analyzing = False

        if st.session_state.analysis_complete:
            st.rerun()

# ==========================================================
# CANDIDATE RESULTS DASHBOARD
# ==========================================================

if (
    st.session_state.analysis_complete
    and st.session_state.candidate is not None
    and st.session_state.match_result is not None
):
    candidate = st.session_state.candidate
    match = st.session_state.match_result
    score = int(match.get("match_score", 0))

    if score >= 80:
        ai_recommendation = "Shortlisted"
    elif score >= 60:
        ai_recommendation = "Manual Review"
    else:
        ai_recommendation = "Rejected"

    # Use manual override if recruiter changed it, else AI recommendation
    recommendation = st.session_state.manual_status_override or ai_recommendation

    if recommendation == "Shortlisted":
        banner_class = "status-shortlist"
        banner_text = "🎉 Shortlisted — Meets key requirements"
    elif recommendation == "Manual Review":
        banner_class = "status-review"
        banner_text = "🟡 Manual Review Recommended — Partial match"
    else:
        banner_class = "status-reject"
        banner_text = "❌ Rejected — Missing core requirements"

    # TOP SUMMARY HEADER
    st.divider()
    top_left, top_mid, top_right = st.columns([3, 1, 1])

    with top_left:
        st.subheader(candidate.get("candidate_name") or "Candidate Profile")
        meta = [
            candidate.get("email", ""),
            candidate.get("location", "")
        ]
        st.caption(" • ".join([m for m in meta if m]) or "Contact details extracted")

    with top_mid:
        st.metric("AI Match Score", f"{score}%")

    with top_right:
        st.metric("Status", recommendation)

    st.progress(score / 100)
    st.markdown(
        f'<div class="status-banner {banner_class}">{banner_text}</div>',
        unsafe_allow_html=True
    )

    # TABS
    tab_match, tab_profile, tab_docs = st.tabs([
        "🎯 Match Analysis",
        "👤 Candidate Profile",
        "📄 Documents & Downloads"
    ])

    # ------------------------------------------------------
    # TAB 1: MATCH ANALYSIS
    # ------------------------------------------------------
    with tab_match:
        col1, col2 = st.columns(2)

        with col1:
            with st.container(border=True):
                st.markdown("#### ✅ Matching Skills")
                render_pills(
                    match.get("matching_skills", []),
                    css_class="pill-green",
                    empty_text="No matching skills listed."
                )

        with col2:
            with st.container(border=True):
                st.markdown("#### ❌ Missing Skills")
                render_pills(
                    match.get("missing_skills", []),
                    css_class="pill-red",
                    empty_text="No missing skills identified."
                )

        col3, col4 = st.columns(2)

        with col3:
            with st.container(border=True):
                st.markdown("#### 💪 Strengths")
                strengths = match.get("strengths", [])
                if strengths:
                    for item in strengths:
                        st.markdown(f"- {item}")
                else:
                    st.caption("No strengths available.")

        with col4:
            with st.container(border=True):
                st.markdown("#### ⚠ Areas for Improvement")
                weaknesses = match.get("weaknesses", [])
                if weaknesses:
                    for item in weaknesses:
                        st.markdown(f"- {item}")
                else:
                    st.caption("No weaknesses identified.")

        if match.get("recommendation"):
            st.info(f"**AI Summary:** {match.get('recommendation')}")

    # ------------------------------------------------------
    # TAB 2: CANDIDATE PROFILE
    # ------------------------------------------------------
    with tab_profile:
        with st.container(border=True):
            st.markdown("#### Contact & Professional Details")
            p1, p2 = st.columns(2)
            with p1:
                st.write(f"**Name:** {candidate.get('candidate_name') or 'Not Available'}")
                st.write(f"**Email:** {candidate.get('email') or 'Not Available'}")
                st.write(f"**Phone:** {candidate.get('phone') or 'Not Available'}")
                st.write(f"**Location:** {candidate.get('location') or 'Not Available'}")
            with p2:
                st.write(f"**Experience:** {candidate.get('experience') or 'Not Available'}")
                st.write(f"**Current Role:** {candidate.get('current_role') or 'Not Available'}")
                st.write(f"**Company:** {candidate.get('company') or 'Not Available'}")
                st.write(f"**LinkedIn:** {candidate.get('linkedin') or 'Not Available'}")

        with st.container(border=True):
            st.markdown("#### 📝 Professional Summary")
            st.write(candidate.get("summary") or "Summary not available.")

        s1, s2 = st.columns(2)
        with s1:
            with st.container(border=True):
                st.markdown("#### 💻 Technical Skills")
                render_pills(candidate.get("technical_skills", []), css_class="pill-blue")
        with s2:
            with st.container(border=True):
                st.markdown("#### 🤝 Soft Skills")
                render_pills(candidate.get("soft_skills", []), css_class="pill-gray")

        e1, e2 = st.columns(2)
        with e1:
            with st.container(border=True):
                st.markdown("#### 🎓 Education")
                education = candidate.get("education", [])
                if education:
                    for item in education:
                        if isinstance(item, dict):
                            degree = item.get("degree", "Degree")
                            inst = item.get("institution", "")
                            dates = item.get("dates") or item.get("year") or ""
                            details = item.get("details", "")
                            st.markdown(f"**{degree}**")
                            sub = " | ".join([x for x in [inst, dates] if x])
                            if sub:
                                st.caption(sub)
                            if details:
                                st.write(details)
                        else:
                            st.markdown(f"- {item}")
                else:
                    st.caption("Not Available")

        with e2:
            with st.container(border=True):
                st.markdown("#### 📁 Projects")
                projects = candidate.get("projects", [])
                if projects:
                    for project in projects:
                        if isinstance(project, dict):
                            name = project.get("name") or project.get("project_name") or "Project"
                            desc = project.get("description", "")
                            st.markdown(f"**{name}**")
                            if desc:
                                st.write(desc)
                        else:
                            st.markdown(f"- {project}")
                else:
                    st.caption("Not Available")

        c1, c2 = st.columns(2)
        with c1:
            with st.container(border=True):
                st.markdown("#### 📜 Certifications")
                certs = candidate.get("certifications", [])
                if certs:
                    for cert in certs:
                        st.markdown(f"- {cert}")
                else:
                    st.caption("Not Available")
        with c2:
            with st.container(border=True):
                st.markdown("#### 🌍 Languages")
                languages = candidate.get("languages", [])
                if languages:
                    render_pills(languages, css_class="pill-gray")
                else:
                    st.caption("Not Available")

    # ------------------------------------------------------
    # TAB 3: DOCUMENTS & DOWNLOADS
    # ------------------------------------------------------
    with tab_docs:
        d1, d2 = st.columns(2)
        with d1:
            st.markdown("#### Resume Text")
            st.text_area("Resume", st.session_state.resume_text, height=300, label_visibility="collapsed")
        with d2:
            st.markdown("#### Job Description Text")
            st.text_area("JD", st.session_state.jd_text, height=300, label_visibility="collapsed")

        report = f"""AI RESUME SCREENING REPORT

Candidate Name: {candidate.get('candidate_name', '')}
Email: {candidate.get('email', '')}
Phone: {candidate.get('phone', '')}
Location: {candidate.get('location', '')}
Experience: {candidate.get('experience', '')}

Overall Match Score: {score}%
Recruitment Decision: {recommendation}

----------------------------------------
Matching Skills
{chr(10).join(match.get("matching_skills", []))}

----------------------------------------
Missing Skills
{chr(10).join(match.get("missing_skills", []))}

----------------------------------------
Strengths
{chr(10).join(match.get("strengths", []))}

----------------------------------------
Weaknesses
{chr(10).join(match.get("weaknesses", []))}
"""

        b1, b2 = st.columns(2)
        with b1:
            st.download_button(
                "📄 Download Screening Report (.txt)",
                data=report,
                file_name="AI_Resume_Screening_Report.txt",
                mime="text/plain",
                use_container_width=True
            )
        with b2:
            st.download_button(
                "⬇ Download Candidate Profile (.json)",
                data=json.dumps(candidate, indent=4),
                file_name="candidate_profile.json",
                mime="application/json",
                use_container_width=True
            )

    # ------------------------------------------------------
    # RECRUITER DECISION (OVERRIDE AI)
    # ------------------------------------------------------
    st.divider()
    st.markdown("### ⚙️ Recruiter Decision (Override AI)")
    st.caption("Accept the AI recommendation or override it manually — saved straight to the database.")

    options = ["Shortlisted", "Manual Review", "Rejected"]
    current_idx = options.index(recommendation) if recommendation in options else 1

    col_dec, col_btn = st.columns([3, 1.2])
    with col_dec:
        manual_decision = st.selectbox(
            "Final Status",
            options,
            index=current_idx,
            key="screen_manual_decision",
        )
    with col_btn:
        st.write("")
        st.write("")
        if st.button("Save Decision", type="primary", use_container_width=True):
            if st.session_state.get("last_screened_id"):
                update_candidate_status(st.session_state["last_screened_id"], manual_decision)
                st.session_state.manual_status_override = manual_decision
                st.success(f"✅ Status updated to **{manual_decision}**")
                st.rerun()
            else:
                st.warning("Candidate ID not returned by `save_candidate()`. Make sure `save_candidate()` in `database.py` returns `cursor.lastrowid`.")

# ==========================================================
# FOOTER
# ==========================================================

st.divider()
st.caption("Demo Project • Powered by Streamlit, Gemini, LangChain & Supabase")
