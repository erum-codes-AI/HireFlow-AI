import os
import tempfile
from datetime import datetime
import streamlit as st

from database import create_database, get_all_jobs, save_candidate
from utils.pdf_parser import extract_pdf_text
from utils.docx_parser import extract_docx_text
from utils.resume_parser import parse_resume
from utils.jd_matcher import match_resume_with_jd

create_database()

UPLOAD_DIR = "uploads/resumes"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ==========================================================
# CLEAN PUBLIC CAREERS CSS
# ==========================================================
st.markdown("""
<style>
    .career-hero {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
        color: #ffffff;
        padding: 2rem 2.2rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
    }
    .career-hero h1 {
        color: #ffffff !important;
        margin-bottom: 0.3rem;
        font-size: 2rem;
    }
    .career-hero p {
        color: #cbd5e1;
        margin: 0;
        font-size: 1.02rem;
    }
    .job-title {
        font-size: 1.2rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 0.2rem;
    }
    .badge {
        display: inline-block;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-right: 0.35rem;
    }
    .badge-open { background: #dcfce7; color: #166534; }
    .badge-dept { background: #e0f2fe; color: #075985; }
    .fit-strong  { background: #dcfce7; color: #166534; font-weight: 700; padding: 0.22rem 0.7rem; border-radius: 10px; font-size: 0.82rem; }
    .fit-good    { background: #fef3c7; color: #92400e; font-weight: 700; padding: 0.22rem 0.7rem; border-radius: 10px; font-size: 0.82rem; }
    .fit-partial { background: #f1f5f9; color: #475569; font-weight: 700; padding: 0.22rem 0.7rem; border-radius: 10px; font-size: 0.82rem; }
</style>
""", unsafe_allow_html=True)


# ==========================================================
# HELPER FUNCTIONS
# ==========================================================
def extract_text_from_upload(uploaded_file):
    suffix = os.path.splitext(uploaded_file.name)[1].lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.getbuffer())
        tmp_path = tmp.name

    try:
        if suffix == ".pdf":
            return extract_pdf_text(tmp_path)
        elif suffix in (".docx", ".doc"):
            return extract_docx_text(tmp_path)
        return ""
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def save_resume_bytes(file_bytes, original_name):
    filename = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + original_name
    save_path = os.path.join(UPLOAD_DIR, filename)
    with open(save_path, "wb") as f:
        f.write(file_bytes)
    return save_path


def fit_label_html(score):
    """Candidate-facing friendly fit label (no raw percentage shown)."""
    score = int(score or 0)
    if score >= 80:
        return '<span class="fit-strong">★ Strong Fit</span>'
    elif score >= 60:
        return '<span class="fit-good">Good Fit</span>'
    return '<span class="fit-partial">Partial Fit</span>'


# ==========================================================
# SESSION STATE
# ==========================================================
for key, default in [
    ("portal_parsed", None),
    ("portal_resume_text", ""),
    ("portal_matches", {}),
    ("portal_resume_bytes", None),
    ("portal_resume_name", None),
    ("applied_jobs", set()),
]:
    if key not in st.session_state:
        st.session_state[key] = default


# ==========================================================
# APPLY MODAL (ONE-CLICK GUEST APPLICATION — PREVENTS DUPLICATES)
# ==========================================================
@st.dialog("🚀 Apply for Position", width="large")
def open_apply_modal(job, pre_parsed=None, pre_text="", pre_match=None, pre_bytes=None, pre_name=None):
    j_id, j_title, j_dept, j_desc, _, _ = job

    st.markdown(f"### {j_title}")
    if j_dept:
        st.caption(f"Department: {j_dept}")

    # Already submitted view (hides form so user cannot submit again)
    if j_id in st.session_state["applied_jobs"]:
        st.success(f"✅ **Application submitted for {j_title}!**")
        st.info("Thank you for applying. Our recruiting team will review your application and contact you if you are selected for the next stage.")
        if st.button("Close", type="primary", use_container_width=True):
            st.rerun()
        return

    if pre_match:
        st.markdown(
            f"Automated estimate for this role: {fit_label_html(pre_match.get('match_score', 0))}",
            unsafe_allow_html=True,
        )

    st.caption(
        "ℹ️ **Note:** This AI match is an automated skill estimate to help you discover relevant roles. "
        "It does **not** guarantee shortlisting, an interview, or employment — all applications are reviewed by our hiring team."
    )

    st.divider()

    with st.form(f"apply_form_{j_id}", clear_on_submit=True):
        name = st.text_input(
            "Full Name *",
            value=(pre_parsed.get("candidate_name") or "") if pre_parsed else "",
            placeholder="e.g., Ayesha Khan",
        )
        email = st.text_input(
            "Email Address *",
            value=(pre_parsed.get("email") or "") if pre_parsed else "",
            placeholder="e.g., ayesha@example.com",
        )
        phone = st.text_input(
            "Phone Number",
            value=(pre_parsed.get("phone") or "") if pre_parsed else "",
            placeholder="e.g., +92 300 1234567",
        )
        location = st.text_input(
            "Location",
            value=(pre_parsed.get("location") or "") if pre_parsed else "",
            placeholder="e.g., Lahore, Pakistan",
        )

        if pre_bytes and pre_name:
            st.success(f"📎 Using your uploaded resume: **{pre_name}**")
            new_resume = st.file_uploader(
                "Or upload a different resume (optional)",
                type=["pdf", "docx"],
            )
        else:
            new_resume = st.file_uploader(
                "Upload Resume (PDF or DOCX) *",
                type=["pdf", "docx"],
            )

        submitted = st.form_submit_button("✅ Submit Application", type="primary", use_container_width=True)

    if submitted:
        if not name.strip() or not email.strip():
            st.error("Please enter your **Full Name** and **Email Address**.")
            return

        if not new_resume and not pre_bytes:
            st.error("Please upload your **Resume (PDF or DOCX)** to apply.")
            return

        with st.spinner("Submitting your application..."):
            if new_resume:
                resume_text = extract_text_from_upload(new_resume)
                candidate_data = parse_resume(resume_text)
                match_result = match_resume_with_jd(resume_text, j_desc)
                resume_path = save_resume_bytes(new_resume.getvalue(), new_resume.name)
            else:
                candidate_data = dict(pre_parsed) if pre_parsed else {}
                match_result = dict(pre_match) if pre_match else match_resume_with_jd(pre_text, j_desc)
                resume_path = save_resume_bytes(pre_bytes, pre_name)

            # Form values take priority
            candidate_data["candidate_name"] = name.strip()
            candidate_data["email"] = email.strip()
            candidate_data["phone"] = phone.strip() or candidate_data.get("phone")
            candidate_data["location"] = location.strip() or candidate_data.get("location")

            save_candidate(
                candidate=candidate_data,
                match_result=match_result,
                resume_path=resume_path,
                job_id=j_id,
                source="candidate_portal",
                is_reviewed=0,
            )

        # Mark this job as applied so the user cannot submit a duplicate
        st.session_state["applied_jobs"].add(j_id)
        st.balloons()
        st.rerun()


# ==========================================================
# HERO HEADER
# ==========================================================
st.markdown("""
<div class="career-hero">
    <h1>🌐 Careers at HireFlow AI</h1>
    <p>Browse open roles, upload your resume once to discover your best-fitting jobs, and apply in seconds — no account required.</p>
</div>
""", unsafe_allow_html=True)

all_jobs = get_all_jobs()
open_jobs = [j for j in all_jobs if j[4] == "Open"]

if not open_jobs:
    st.info("There are no open positions right now. Please check back soon!")
    st.stop()

# ==========================================================
# AI JOB MATCHER BAR (UPLOAD ONCE -> RANK ALL OPEN JOBS)
# ==========================================================
with st.container(border=True):
    st.markdown("### 🤖 Find My Best Matching Jobs")
    st.caption("Upload your resume once and our AI will sort open roles by skill fit.")

    m1, m2 = st.columns([3, 1.2])
    with m1:
        matcher_file = st.file_uploader(
            "Upload your resume (PDF or DOCX)",
            type=["pdf", "docx"],
            label_visibility="collapsed",
            key="matcher_uploader",
        )
    with m2:
        run_match = st.button("✨ Match My Resume", type="primary", use_container_width=True)

    st.caption(
        "ℹ️ **Disclaimer:** Automated fit labels are estimates to help you find relevant openings. "
        "They do **not** guarantee shortlisting, an interview, or a job offer."
    )

    if run_match:
        if not matcher_file:
            st.warning("Please upload your resume first.")
        else:
            with st.spinner("Scanning your resume against all open jobs..."):
                resume_text = extract_text_from_upload(matcher_file)
                parsed = parse_resume(resume_text)
                matches = {}
                for job in open_jobs:
                    j_id, _, _, j_desc, _, _ = job
                    matches[j_id] = match_resume_with_jd(resume_text, j_desc)

                st.session_state["portal_parsed"] = parsed
                st.session_state["portal_resume_text"] = resume_text
                st.session_state["portal_matches"] = matches
                st.session_state["portal_resume_bytes"] = matcher_file.getvalue()
                st.session_state["portal_resume_name"] = matcher_file.name

            st.success(f"✅ Done! Sorted **{len(open_jobs)}** open roles based on your skills.")

# ==========================================================
# SEARCH & FILTER OPEN JOBS
# ==========================================================
s1, s2 = st.columns([3, 1.2])
with s1:
    search_job = st.text_input("🔍 Search Jobs", placeholder="Search by role title or department...")
with s2:
    depts = sorted({j[2] for j in open_jobs if j[2]})
    dept_filter = st.selectbox("Department", ["All Departments"] + depts)

filtered_jobs = open_jobs
if search_job.strip():
    q = search_job.strip().lower()
    filtered_jobs = [
        j for j in filtered_jobs
        if q in (j[1] or "").lower() or q in (j[2] or "").lower()
    ]
if dept_filter != "All Departments":
    filtered_jobs = [j for j in filtered_jobs if j[2] == dept_filter]

matches_map = st.session_state["portal_matches"]
if matches_map:
    filtered_jobs = sorted(
        filtered_jobs,
        key=lambda j: int(matches_map.get(j[0], {}).get("match_score", 0)),
        reverse=True,
    )

st.divider()
st.subheader(f"💼 Open Positions ({len(filtered_jobs)})")

# ==========================================================
# OPEN JOB CARDS
# ==========================================================
for job in filtered_jobs:
    j_id, j_title, j_dept, j_desc, j_status, j_created = job
    match_info = matches_map.get(j_id)
    already_applied = j_id in st.session_state["applied_jobs"]

    with st.container(border=True):
        c1, c2 = st.columns([3.5, 1.2])
        with c1:
            st.markdown(f'<div class="job-title">{j_title}</div>', unsafe_allow_html=True)
            badges = '<span class="badge badge-open">Open</span>'
            if j_dept:
                badges += f'<span class="badge badge-dept">{j_dept}</span>'
            if match_info:
                badges += f' &nbsp; {fit_label_html(match_info.get("match_score", 0))}'
            st.markdown(badges, unsafe_allow_html=True)
            st.write("")
            with st.expander("View Job Description"):
                st.write(j_desc)

            if match_info:
                matched_skills = match_info.get("matching_skills") or []
                if matched_skills:
                    st.caption(f"✅ Matching skills: {', '.join(matched_skills[:6])}")

        with c2:
            st.write("")
            if already_applied:
                st.button("✅ Applied", key=f"applied_btn_{j_id}", disabled=True, use_container_width=True)
            else:
                if st.button("Apply Now →", key=f"apply_btn_{j_id}", type="primary", use_container_width=True):
                    open_apply_modal(
                        job,
                        pre_parsed=st.session_state["portal_parsed"],
                        pre_text=st.session_state["portal_resume_text"],
                        pre_match=match_info,
                        pre_bytes=st.session_state["portal_resume_bytes"],
                        pre_name=st.session_state["portal_resume_name"],
                    )
