import json
import os
import urllib.request
import streamlit as st

from database import (
    create_database,
    get_all_jobs,
    get_candidates_by_job,
    update_candidate_status,
    delete_candidate,
    mark_candidate_reviewed,
    get_resume_signed_url,
)

from utils.ui_theme import apply_modern_ui

create_database()
apply_modern_ui("Explore active job postings, ranked candidates, and full AI resume evaluations.")

# ==========================================================
# MODERN PORTAL CSS (LIGHT & CLEAN ATS LOOK)
# ==========================================================
st.markdown("""
<style>
    .hero-subtitle {
        color: #64748b;
        font-size: 1rem;
        margin-top: -0.5rem;
        margin-bottom: 1rem;
    }
    .job-card-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 0.2rem;
    }
    .job-card-meta {
        font-size: 0.85rem;
        color: #64748b;
        margin-bottom: 0.6rem;
    }
    .badge {
        display: inline-block;
        padding: 0.18rem 0.6rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-right: 0.35rem;
    }
    .badge-open { background: #dcfce7; color: #166534; }
    .badge-closed { background: #fee2e2; color: #991b1b; }
    .badge-shortlisted { background: #dcfce7; color: #166534; }
    .badge-review { background: #fef3c7; color: #92400e; }
    .badge-rejected { background: #fee2e2; color: #991b1b; }
    .badge-new { background: #dbeafe; color: #1d4ed8; }
    .score-pill {
        display: inline-block;
        padding: 0.25rem 0.7rem;
        border-radius: 10px;
        font-weight: 700;
        font-size: 0.95rem;
    }
    .score-high { background: #dcfce7; color: #166534; }
    .score-mid { background: #fef3c7; color: #92400e; }
    .score-low { background: #fee2e2; color: #991b1b; }
    .skill-chip {
        display: inline-block;
        padding: 0.2rem 0.55rem;
        margin: 0.15rem 0.2rem 0.15rem 0;
        border-radius: 6px;
        font-size: 0.8rem;
        font-weight: 500;
    }
    .chip-match { background: #e0f2fe; color: #075985; }
    .chip-miss { background: #ffe4e6; color: #9f1239; }
    .chip-neutral { background: #f1f5f9; color: #334155; }
</style>
""", unsafe_allow_html=True)


# ==========================================================
# HELPER FUNCTIONS
# ==========================================================
def safe_json_loads(raw):
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(raw)
    except Exception:
        return {}


def status_badge_html(status):
    if status == "Shortlisted":
        return '<span class="badge badge-shortlisted">✅ Shortlisted</span>'
    elif status == "Manual Review":
        return '<span class="badge badge-review">🟡 Manual Review</span>'
    return '<span class="badge badge-rejected">❌ Rejected</span>'


def new_badge_html(is_new):
    if is_new:
        return '<span class="badge badge-new">🆕 NEW</span>'
    return ""


def score_pill_html(score):
    score = int(score or 0)
    if score >= 80:
        cls = "score-high"
    elif score >= 60:
        cls = "score-mid"
    else:
        cls = "score-low"
    return f'<span class="score-pill {cls}">{score}% Match</span>'


def render_chips(items, css_class):
    if not items:
        return '<span style="color:#94a3b8;font-size:0.85rem;">None listed</span>'
    if isinstance(items, str):
        items = [x.strip() for x in items.split(",") if x.strip()]
    return "".join(f'<span class="skill-chip {css_class}">{item}</span>' for item in items)


# ==========================================================
# POP-UP MODAL: FULL CANDIDATE RESUME ANALYSIS (3-TAB VIEW)
# ==========================================================
@st.dialog("📄 Candidate Full Analysis", width="large")
def show_candidate_modal(candidate, job_title="Unassigned"):
    cand_id = candidate.get("id")
    name = candidate.get("name") or "Unnamed Candidate"
    email = candidate.get("email") or "N/A"
    phone = candidate.get("phone") or "N/A"
    location = candidate.get("location") or "N/A"
    experience = candidate.get("experience") or "N/A"
    score = int(candidate.get("score") or 0)
    status = candidate.get("recommendation") or "Rejected"
    ai_summary = candidate.get("ai_summary") or ""
    resume_path = candidate.get("resume_path") or ""
    created_at = candidate.get("created_at") or ""

    parsed = safe_json_loads(candidate.get("candidate_json"))
    match_data = safe_json_loads(candidate.get("match_json"))

    # Header
    h1, h2 = st.columns([3, 1.2])
    with h1:
        st.markdown(f"## {name}")
        st.markdown(
            f"{status_badge_html(status)} &nbsp; **Applied for:** {job_title}",
            unsafe_allow_html=True,
        )
    with h2:
        st.markdown(score_pill_html(score), unsafe_allow_html=True)
        st.progress(min(max(score, 0), 100) / 100)

    if status == "Shortlisted":
        st.success("🎉 Recommended to Shortlist — Meets key requirements")
    elif status == "Manual Review":
        st.warning("🟡 Manual Review — Worth a closer look by the recruiter")
    else:
        st.error("❌ Not Recommended — Does not meet key requirements")

    tab_match, tab_profile, tab_docs = st.tabs([
        "🎯 Match Analysis",
        "👤 Candidate Profile",
        "📄 Documents",
    ])

    # TAB 1: MATCH ANALYSIS
    with tab_match:
        matched_skills = (
            match_data.get("matching_skills")
            or match_data.get("matched_skills")
            or []
        )
        missing_skills = (
            match_data.get("missing_skills")
            or match_data.get("skill_gaps")
            or []
        )
        strengths = match_data.get("strengths") or []
        improvements = (
            match_data.get("areas_for_improvement")
            or match_data.get("weaknesses")
            or match_data.get("gaps")
            or []
        )
        summary_text = (
            ai_summary
            or match_data.get("recommendation")
            or match_data.get("summary")
            or "No AI summary recorded for this candidate."
        )

        sk1, sk2 = st.columns(2)
        with sk1:
            st.markdown("#### ✅ Matching Skills")
            if matched_skills:
                st.markdown(render_chips(matched_skills, "chip-match"), unsafe_allow_html=True)
            else:
                st.caption("No matching skills recorded.")

        with sk2:
            st.markdown("#### ❌ Missing Skills")
            if missing_skills:
                st.markdown(render_chips(missing_skills, "chip-miss"), unsafe_allow_html=True)
            else:
                st.caption("No missing skills identified.")

        st.divider()

        st.markdown("#### 💪 Strengths")
        if isinstance(strengths, list) and strengths:
            for s in strengths:
                st.markdown(f"- {s}")
        elif isinstance(strengths, str) and strengths.strip():
            st.write(strengths)
        else:
            st.caption("No strengths recorded.")

        st.markdown("#### ⚠ Areas for Improvement")
        if isinstance(improvements, list) and improvements:
            for item in improvements:
                st.markdown(f"- {item}")
        elif isinstance(improvements, str) and improvements.strip():
            st.write(improvements)
        else:
            st.caption("None notable given the job requirements.")

        st.divider()
        st.info(f"**AI Summary:** {summary_text}")

    # TAB 2: CANDIDATE PROFILE
    with tab_profile:
        c1, c2, c3 = st.columns(3)
        c1.markdown(f"**📧 Email**\n\n{email}")
        c2.markdown(f"**📞 Phone**\n\n{phone}")
        c3.markdown(f"**📍 Location**\n\n{location}")

        st.divider()

        if experience and experience != "N/A":
            st.markdown("#### 💼 Experience")
            st.markdown(experience)

        if parsed:
            skills = parsed.get("skills") or (
                (parsed.get("technical_skills") or []) + (parsed.get("soft_skills") or [])
            )
            if skills:
                st.markdown("#### 🛠 Skills")
                st.markdown(render_chips(skills, "chip-neutral"), unsafe_allow_html=True)

            edu = parsed.get("education")
            if edu:
                st.markdown("#### 🎓 Education")
                if isinstance(edu, list):
                    for item in edu:
                        if isinstance(item, dict):
                            degree = item.get("degree", "Degree")
                            inst = item.get("institution", "")
                            dates = item.get("dates") or item.get("year") or ""
                            st.markdown(f"**{degree}**")
                            sub = " | ".join([x for x in [inst, dates] if x])
                            if sub:
                                st.caption(sub)
                        else:
                            st.markdown(f"- {item}")
                else:
                    st.write(edu)

            proj = parsed.get("projects")
            if proj:
                st.markdown("#### 🚀 Projects")
                if isinstance(proj, list):
                    for item in proj:
                        if isinstance(item, dict):
                            p_name = item.get("project_name") or item.get("title") or item.get("name") or "Project"
                            techs = item.get("technologies") or []
                            desc = item.get("description", "")
                            st.markdown(f"**{p_name}**")
                            if techs:
                                st.markdown(render_chips(techs, "chip-neutral"), unsafe_allow_html=True)
                            if desc:
                                st.write(desc)
                        else:
                            st.markdown(f"- {item}")
                else:
                    st.write(proj)
            certs = parsed.get("certifications")
            if certs:
                st.markdown("#### 📜 Certifications")
                if isinstance(certs, list):
                    for item in certs:
                        st.markdown(f"- {item}")
                else:
                    st.write(certs)
        else:
            st.info("Detailed parsed profile is available for resumes screened after the database upgrade.")

    # TAB 3: DOCUMENTS
    with tab_docs:
        st.markdown("#### 📎 Resume Document")
        if resume_path and os.path.exists(resume_path):
            with open(resume_path, "rb") as f:
                file_bytes = f.read()

            st.download_button(
                "⬇️ Download Original Resume",
                data=file_bytes,
                file_name=os.path.basename(resume_path),
                use_container_width=True,
                type="primary",
                key=f"dl_local_{cand_id}",
            )

        elif resume_path and resume_path.startswith("resumes/"):
            signed_url = get_resume_signed_url(resume_path, expires_in=3600)
            if signed_url:
                st.link_button(
                    "🔗 Open Original Resume in New Tab",
                    url=signed_url,
                    use_container_width=True,
                    type="primary",
                )

                try:
                    with urllib.request.urlopen(signed_url, timeout=15) as resp:
                        file_bytes = resp.read()
                    st.download_button(
                        "⬇️ Download Original Resume",
                        data=file_bytes,
                        file_name=os.path.basename(resume_path),
                        use_container_width=True,
                        key=f"dl_cloud_{cand_id}",
                    )
                except Exception as e:
                    st.caption(f"Direct download unavailable: {e}")
            else:
                st.warning("Resume is stored in Supabase Storage, but a signed link could not be generated.")
        else:
            st.warning("Resume file not found on disk (it may have been moved or cleared).")

        if match_data or parsed:
            st.divider()
            st.markdown("#### 📊 Export Evaluation Report")
            report_payload = json.dumps(
                {
                    "candidate": parsed or {"name": name, "email": email, "phone": phone, "location": location},
                    "match_analysis": match_data,
                    "status": status,
                    "score": score,
                    "job_title": job_title,
                },
                indent=2,
            )
            st.download_button(
                "⬇️ Download JSON Report",
                data=report_payload,
                file_name=f"{name.replace(' ', '_')}_analysis.json",
                mime="application/json",
                use_container_width=True,
            )

    # RECRUITER ACTIONS FOOTER
    st.divider()
    st.markdown("### ⚙️ Recruiter Decision")
    st.caption("Override the AI recommendation if needed — your manual decision will be saved to the database.")

    a1, a2 = st.columns([3, 1])

    with a1:
        options = ["Shortlisted", "Manual Review", "Rejected"]
        current_idx = options.index(status) if status in options else 2
        new_status = st.selectbox(
            "Final Decision (Override AI)",
            options,
            index=current_idx,
            key=f"modal_status_{cand_id}",
        )
        if new_status != status:
            update_candidate_status(cand_id, new_status)
            st.success(f"Decision updated to **{new_status}**")
            st.rerun()

    with a2:
        st.write("")
        st.write("")
        if st.button("🗑 Delete", key=f"modal_del_{cand_id}", use_container_width=True):
            delete_candidate(cand_id)
            st.rerun()

    if created_at:
        st.caption(f"Screened on: {created_at} • Candidate ID: #{cand_id}")


# ==========================================================
# REUSABLE CANDIDATE LIST RENDERER
# ==========================================================
def render_candidate_list(candidates_to_show, job_map, active_job_title=None, show_legacy_toggle=False):
    if show_legacy_toggle:
        include_legacy = st.checkbox(
            "Show Unassigned / Legacy candidates",
            value=False,
            help="Show old candidates not linked to a specific job posting.",
        )
        if not include_legacy:
            candidates_to_show = [c for c in candidates_to_show if c.get("job_id") in job_map]

    # Compact KPI Row
    total = len(candidates_to_show)
    shortlisted = sum(1 for c in candidates_to_show if c.get("recommendation") == "Shortlisted")
    review = sum(1 for c in candidates_to_show if c.get("recommendation") == "Manual Review")
    rejected = sum(1 for c in candidates_to_show if c.get("recommendation") not in ("Shortlisted", "Manual Review"))

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Candidates", total)
    k2.metric("✅ Shortlisted", shortlisted)
    k3.metric("🟡 Manual Review", review)
    k4.metric("❌ Rejected", rejected)

    st.divider()

    # Search & Filter Bar
    f1, f2, f3 = st.columns([2.5, 1.5, 1.2])
    with f1:
        search_query = st.text_input("🔍 Search Candidate", placeholder="Search by name or email...")
    with f2:
        status_filter = st.selectbox("Status", ["All", "Shortlisted", "Manual Review", "Rejected"])
    with f3:
        sort_by = st.selectbox("Sort By", ["Highest Score", "Newest First"])

    filtered = candidates_to_show

    if search_query.strip():
        q = search_query.strip().lower()
        filtered = [
            c for c in filtered
            if q in (c.get("name") or "").lower() or q in (c.get("email") or "").lower()
        ]

    if status_filter != "All":
        filtered = [c for c in filtered if c.get("recommendation") == status_filter]

    if sort_by == "Highest Score":
        filtered = sorted(filtered, key=lambda c: int(c.get("score") or 0), reverse=True)
    else:
        filtered = sorted(filtered, key=lambda c: c.get("id") or 0, reverse=True)

    if not filtered:
        st.info("No candidates match the selected job or filter.")
        return

    # Clean candidate cards with quick override dropdown
    for rank, cand in enumerate(filtered, start=1):
        cand_id = cand.get("id")
        name = cand.get("name") or "Unnamed Candidate"
        email = cand.get("email") or "No email"
        score = int(cand.get("score") or 0)
        status = cand.get("recommendation") or "Rejected"
        is_new = cand.get("is_reviewed", 1) == 0
        cand_job_id = cand.get("job_id")
        cand_job_title = (
            job_map[cand_job_id][1]
            if cand_job_id in job_map
            else "Unassigned / Legacy"
        )

        with st.container(border=True):
            c1, c2, c3 = st.columns([3.2, 1.3, 2.0])

            with c1:
                rank_label = f"#{rank}" if sort_by == "Highest Score" else f"ID {cand_id}"
                st.markdown(
                    f"**{rank_label} &nbsp; {name}** &nbsp; {new_badge_html(is_new)}{status_badge_html(status)}",
                    unsafe_allow_html=True,
                )
                meta_parts = [f"📧 {email}"]
                if active_job_title is None:
                    meta_parts.append(f"🏷 {cand_job_title}")
                st.caption("  •  ".join(meta_parts))

            with c2:
                st.markdown(score_pill_html(score), unsafe_allow_html=True)
                st.progress(min(max(score, 0), 100) / 100)

            with c3:
                options = ["Shortlisted", "Manual Review", "Rejected"]
                curr_idx = options.index(status) if status in options else 2
                quick_decision = st.selectbox(
                    "Decision",
                    options,
                    index=curr_idx,
                    key=f"quick_status_{cand_id}",
                    label_visibility="collapsed",
                )
                if quick_decision != status:
                    update_candidate_status(cand_id, quick_decision)
                    st.rerun()

                if st.button("View Full Analysis", key=f"view_cand_{cand_id}", use_container_width=True):
                    if is_new:
                        mark_candidate_reviewed(cand_id)
                    show_candidate_modal(cand, cand_job_title)


# ==========================================================
# PAGE HEADER & TOP JOB SELECTOR
# ==========================================================
st.title("👥 Recruiter Dashboard")
st.markdown(
    '<p class="hero-subtitle">Explore open job postings, review ranked candidates, and open full AI evaluations.</p>',
    unsafe_allow_html=True,
)

jobs = get_all_jobs()
all_candidates = get_candidates_by_job(job_id=None)

job_map = {j[0]: j for j in jobs}
job_options = {"ALL": "All Jobs (Overview)"}
for j in jobs:
    j_id, j_title, j_dept, _, j_status, _ = j
    label = f"{j_title}" + (f" — {j_dept}" if j_dept else "") + f" ({j_status})"
    job_options[j_id] = label

if "selected_dashboard_job" not in st.session_state:
    st.session_state["selected_dashboard_job"] = "ALL"

sel_col, btn_col = st.columns([4, 1])
with sel_col:
    keys_list = list(job_options.keys())
    current_key = st.session_state["selected_dashboard_job"]
    if current_key not in keys_list:
        current_key = "ALL"
        st.session_state["selected_dashboard_job"] = "ALL"

    picked = st.selectbox(
        "Filter by Job Position",
        options=keys_list,
        index=keys_list.index(current_key),
        format_func=lambda k: job_options[k],
    )
    if picked != st.session_state["selected_dashboard_job"]:
        st.session_state["selected_dashboard_job"] = picked
        st.rerun()

with btn_col:
    st.write("")
    st.write("")
    if st.session_state["selected_dashboard_job"] != "ALL":
        if st.button("← All Job Cards", use_container_width=True):
            st.session_state["selected_dashboard_job"] = "ALL"
            st.rerun()

# ==========================================================
# MAIN CONTENT (CLEAN TABBED OVERVIEW OR SINGLE JOB VIEW)
# ==========================================================
selected_job = st.session_state["selected_dashboard_job"]

if selected_job == "ALL":
    tab_jobs, tab_cands = st.tabs(["💼 Job Positions", "👥 Ranked Candidates"])

    with tab_jobs:
        if not jobs:
            st.info("No jobs created yet. Go to **Jobs Management** in the sidebar to add your first job.")
        else:
            cols = st.columns(3)
            for idx, job in enumerate(jobs):
                j_id, j_title, j_dept, _, j_status, j_created = job
                job_cands = [c for c in all_candidates if c.get("job_id") == j_id]
                count = len(job_cands)
                shortlisted_count = sum(1 for c in job_cands if c.get("recommendation") == "Shortlisted")
                top_score = max((int(c.get("score") or 0) for c in job_cands), default=0)
                badge_cls = "badge-open" if j_status == "Open" else "badge-closed"
                badge_txt = "Open" if j_status == "Open" else "Closed"

                with cols[idx % 3]:
                    with st.container(border=True):
                        st.markdown(
                            f'<div class="job-card-title">{j_title}</div>'
                            f'<div class="job-card-meta">'
                            f'<span class="badge {badge_cls}" style="margin-right:0.45rem;">{badge_txt}</span>'
                            f'<span>{j_dept or "General"}</span></div>',
                            unsafe_allow_html=True,
                        )
                        m1, m2, m3 = st.columns(3)
                        m1.metric("Applicants", count)
                        m2.metric("Shortlisted", shortlisted_count)
                        m3.metric("Top Score", f"{top_score}%")

                        if st.button("View Candidates →", key=f"open_job_{j_id}", use_container_width=True, type="primary"):
                            st.session_state["selected_dashboard_job"] = j_id
                            st.rerun()

    with tab_cands:
        render_candidate_list(all_candidates, job_map, active_job_title=None, show_legacy_toggle=True)
else:
    job_row = job_map.get(selected_job)
    j_id, j_title, j_dept, j_desc, j_status, j_created = job_row
    candidates_to_show = get_candidates_by_job(j_id)

    badge_cls = "badge-open" if j_status == "Open" else "badge-closed"
    st.markdown(
        f"## {j_title} &nbsp; <span class='badge {badge_cls}'>{j_status}</span>",
        unsafe_allow_html=True,
    )
    if j_dept:
        st.caption(f"Department: {j_dept} • Created: {j_created}")

    with st.expander("View Job Description"):
        st.write(j_desc)

    st.divider()
    render_candidate_list(candidates_to_show, job_map, active_job_title=j_title, show_legacy_toggle=False)
