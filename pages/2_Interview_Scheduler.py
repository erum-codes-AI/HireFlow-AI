import streamlit as st
from datetime import date, time

from database import (
    create_database,
    get_all_jobs,
    get_candidates_by_job,
    schedule_interview,
    get_all_interviews,
    delete_interview,
)

create_database()

st.set_page_config(
    page_title="Interview Scheduler",
    page_icon="📅",
    layout="wide",
)

from utils.ui_theme import apply_modern_ui
apply_modern_ui("Schedule and manage interviews for shortlisted candidates")

st.title("📅 Interview Scheduler")
st.caption("Schedule interviews for shortlisted or review-stage candidates and manage upcoming sessions.")

st.divider()

jobs = get_all_jobs()
job_map = {j[0]: j[1] for j in jobs}
all_candidates = get_candidates_by_job(job_id=None)

tab_schedule, tab_upcoming = st.tabs(["➕ Schedule Interview", "📋 Scheduled Interviews"])

# ----------------------------------------------------------
# TAB 1: SCHEDULE NEW INTERVIEW
# ----------------------------------------------------------
with tab_schedule:
    # Show confirmation banner if an interview was just scheduled
    if st.session_state.get("interview_saved_msg"):
        st.success(st.session_state.pop("interview_saved_msg"))
        st.toast("Interview saved to Supabase!", icon="📅")

    eligible = [
        c for c in all_candidates
        if c.get("recommendation") in ("Shortlisted", "Manual Review")
    ]

    if not eligible:
        st.warning("No Shortlisted or Manual Review candidates found yet. Screen a resume first.")
    else:
        # Optional Job & Status Filter
        f1, f2 = st.columns(2)
        with f1:
            job_filter_opts = {"ALL": "All Jobs"}
            for j in jobs:
                job_filter_opts[j[0]] = j[1]
            selected_job_filter = st.selectbox(
                "Filter by Job",
                options=list(job_filter_opts.keys()),
                format_func=lambda k: job_filter_opts[k],
            )
        with f2:
            include_review = st.checkbox("Include 'Manual Review' candidates", value=False)

        filtered_candidates = eligible
        if selected_job_filter != "ALL":
            filtered_candidates = [c for c in filtered_candidates if c.get("job_id") == selected_job_filter]
        if not include_review:
            filtered_candidates = [c for c in filtered_candidates if c.get("recommendation") == "Shortlisted"]

        filtered_candidates = sorted(
            filtered_candidates,
            key=lambda c: int(c.get("score") or 0),
            reverse=True,
        )

        if not filtered_candidates:
            st.info("No candidates match this filter. Try selecting 'All Jobs' or enabling 'Manual Review'.")
        else:
            cand_options = {}
            for c in filtered_candidates:
                j_title = job_map.get(c.get("job_id"), "Unassigned")
                label = f"{c.get('name')} — {j_title} ({c.get('score', 0)}% • {c.get('recommendation')})"
                cand_options[label] = c

            selected_label = st.selectbox("Select Candidate", list(cand_options.keys()))
            candidate = cand_options[selected_label]

            st.divider()

            with st.form("schedule_interview_form", clear_on_submit=True):
                col1, col2 = st.columns(2)
                with col1:
                    interview_date = st.date_input("Interview Date", min_value=date.today())
                    interview_time = st.time_input("Interview Time", value=time(10, 0))
                    mode = st.selectbox("Interview Mode", ["Online", "Onsite / In-Person"])
                with col2:
                    interviewer = st.text_input("Interviewer Name *", placeholder="e.g., Sarah Ahmed")
                    meeting_link = st.text_input(
                        "Meeting Link / Location",
                        placeholder="https://meet.google.com/... or Office Room 2B",
                    )
                    notes = st.text_area("Recruiter Notes (optional)", height=90)

                submitted = st.form_submit_button(
                    "📅 Confirm & Schedule Interview",
                    type="primary",
                    use_container_width=True,
                )

                if submitted:
                    if not interviewer.strip():
                        st.error("Please enter the Interviewer Name.")
                    else:
                        schedule_interview(
                            candidate_id=candidate["id"],
                            interview_date=interview_date,
                            interview_time=interview_time,
                            interviewer=interviewer,
                            mode=mode,
                            meeting_link=meeting_link,
                            notes=notes,
                        )
                        formatted_time = str(interview_time)[:5]
                        st.session_state["interview_saved_msg"] = (
                            f"✅ Interview scheduled for **{candidate['name']}** on "
                            f"**{interview_date}** at **{formatted_time}**! "
                            "Check the **📋 Scheduled Interviews** tab."
                        )
                        st.rerun()

# ----------------------------------------------------------
# TAB 2: UPCOMING SCHEDULED INTERVIEWS
# ----------------------------------------------------------
with tab_upcoming:
    interviews = get_all_interviews()

    if not interviews:
        st.info("No interviews scheduled yet. Use the **➕ Schedule Interview** tab to book one.")
    else:
        st.metric("Total Scheduled Interviews", len(interviews))
        st.divider()

        for iv in interviews:
            with st.container(border=True):
                c1, c2, c3 = st.columns([3.5, 1.5, 1])
                with c1:
                    name = iv.get("candidate_name") or f"Candidate #{iv.get('candidate_id')}"
                    job_title = iv.get("job_title") or "Unassigned"
                    st.markdown(f"### {name}")
                    st.caption(
                        f"🏷 {job_title}  •  📧 {iv.get('candidate_email') or 'N/A'}  •  "
                        f"👤 Interviewer: {iv.get('interviewer') or 'TBD'}"
                    )
                    if iv.get("meeting_link"):
                        st.markdown(f"**Link / Location:** `{iv['meeting_link']}`")
                    if iv.get("notes"):
                        st.caption(f"📝 {iv['notes']}")

                with c2:
                    time_str = str(iv.get("interview_time") or "")[:5]
                    st.markdown(f"**📅 {iv.get('interview_date')}**")
                    st.markdown(f"⏰ {time_str}")
                    st.caption(f"Mode: {iv.get('mode')}")

                with c3:
                    st.write("")
                    if st.button("🗑 Cancel", key=f"del_iv_{iv['interview_id']}", use_container_width=True):
                        delete_interview(iv["interview_id"])
                        st.toast("Interview cancelled.", icon="🗑")
                        st.rerun()
