import streamlit as st
from database import (
    create_database,
    create_job,
    get_all_jobs,
    get_candidates_by_job,
    update_job,
    update_job_status,
    delete_job,
)

create_database()

st.set_page_config(
    page_title="Jobs Management",
    page_icon="💼",
    layout="wide"
)

from utils.ui_theme import apply_modern_ui
apply_modern_ui("Add and manage Jobs.")

st.title("💼 Jobs Management")
st.caption("Save job descriptions once and reuse them across resume screening and the Recruiter Dashboard.")

st.divider()

# ==========================================================
# TABS: EXISTING JOBS vs. ADD NEW JOB
# ==========================================================
tab_list, tab_add = st.tabs(["📋 Existing Jobs", "➕ Add New Job"])

# ----------------------------------------------------------
# TAB 1: EXISTING JOBS
# ----------------------------------------------------------
with tab_list:
    jobs = get_all_jobs()

    if not jobs:
        st.info("No jobs saved yet. Switch to the **➕ Add New Job** tab to create your first job description.")
    else:
        total_jobs = len(jobs)
        open_jobs = sum(1 for j in jobs if j[4] == "Open")
        closed_jobs = total_jobs - open_jobs

        k1, k2, k3 = st.columns(3)
        k1.metric("Total Jobs", total_jobs)
        k2.metric("Open", open_jobs)
        k3.metric("Closed", closed_jobs)

        st.divider()

        for job in jobs:
            job_id, title, department, description, status, created_at = job
            applicants = get_candidates_by_job(job_id)
            applicant_count = len(applicants)

            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([3.5, 1, 1, 1])

                with c1:
                    badge = "🟢 Open" if status == "Open" else "🔴 Closed"
                    st.markdown(f"### {title}")
                    meta = [m for m in [department, f"{applicant_count} applicant(s)", f"Created {created_at}"] if m]
                    st.caption(f"{badge} • " + " • ".join(meta))

                with c2:
                    if st.button("✏️ Edit", key=f"edit_btn_{job_id}", use_container_width=True):
                        st.session_state["editing_job_id"] = job_id

                with c3:
                    new_status = "Closed" if status == "Open" else "Open"
                    btn_label = "🔒 Close" if status == "Open" else "🔓 Reopen"
                    if st.button(btn_label, key=f"toggle_{job_id}", use_container_width=True):
                        update_job_status(job_id, new_status)
                        st.rerun()

                with c4:
                    if st.button("🗑 Delete", key=f"del_{job_id}", use_container_width=True):
                        delete_job(job_id)
                        st.rerun()

                # Show inline edit form only for the job being edited
                if st.session_state.get("editing_job_id") == job_id:
                    with st.form(f"edit_form_{job_id}"):
                        new_title = st.text_input("Job Title *", value=title)
                        new_dept = st.text_input("Department / Team", value=department or "")
                        new_desc = st.text_area("Job Description *", value=description, height=200)

                        b1, b2 = st.columns(2)
                        save_clicked = b1.form_submit_button("💾 Save Changes", type="primary", use_container_width=True)
                        cancel_clicked = b2.form_submit_button("Cancel", use_container_width=True)

                        if save_clicked:
                            if not new_title.strip() or not new_desc.strip():
                                st.error("Job Title and Description cannot be empty.")
                            else:
                                update_job(job_id, new_title, new_desc, new_dept)
                                st.session_state.pop("editing_job_id", None)
                                st.rerun()

                        if cancel_clicked:
                            st.session_state.pop("editing_job_id", None)
                            st.rerun()
                else:
                    with st.expander("View Job Description"):
                        st.write(description)

# ----------------------------------------------------------
# TAB 2: ADD NEW JOB
# ----------------------------------------------------------
with tab_add:
    # Clear fields BEFORE the widgets are created
    if st.session_state.pop("clear_job_form", False):
        st.session_state["job_title_input"] = ""
        st.session_state["job_dept_input"] = ""
        st.session_state["job_desc_input"] = ""

    # Show success message after rerun
    if st.session_state.get("job_saved_msg"):
        st.success(st.session_state.pop("job_saved_msg"))

    # Initialize form fields in session_state
    for field in ("job_title_input", "job_dept_input", "job_desc_input"):
        if field not in st.session_state:
            st.session_state[field] = ""

    with st.form("add_job_form", clear_on_submit=False):
        title = st.text_input(
            "Job Title *",
            key="job_title_input",
            placeholder="e.g., Junior Python Developer"
        )
        department = st.text_input(
            "Department / Team (optional)",
            key="job_dept_input",
            placeholder="e.g., Backend Engineering"
        )
        description = st.text_area(
            "Job Description *",
            key="job_desc_input",
            height=260,
            placeholder="Paste the complete job description, required skills, and qualifications here..."
        )
        submitted = st.form_submit_button("💾 Save Job", type="primary", use_container_width=True)

        if submitted:
            if not title.strip() or not description.strip():
                st.error("Please enter both a Job Title and a Job Description.")
            else:
                create_job(title, description, department)
                st.session_state["job_saved_msg"] = f"✅ Job **'{title}'** saved! Check the **Existing Jobs** tab."
                st.session_state["clear_job_form"] = True
                st.rerun()
