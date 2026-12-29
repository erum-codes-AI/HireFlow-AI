from datetime import datetime

def generate_interview_email(
    candidate_name,
    interview_date,
    interview_time,
    interviewer,
    mode,
    meeting_link,
    job_title="the Open Position",
):
    subject = f"Interview Invitation - {job_title}"

    # Format time cleanly (e.g., "10:00:00" -> "10:00")
    time_str = str(interview_time)[:5] if interview_time else "TBD"

    # Use "Location" for onsite, "Meeting Link" for online
    link_label = "Location" if "onsite" in str(mode).lower() or "in-person" in str(mode).lower() else "Meeting Link"
    link_block = f"\n{link_label}:\n{meeting_link}\n" if meeting_link else ""

    body = f"""Dear {candidate_name},

Congratulations!

Based on your resume screening results, you have been shortlisted for the next stage of our recruitment process for the {job_title} position.

Interview Details
-----------------
Position    : {job_title}
Date        : {interview_date}
Time        : {time_str}
Interviewer : {interviewer}
Mode        : {mode}
{link_block}
Please be available 10 minutes before your scheduled interview.

If you have any questions, feel free to reply to this email.

Regards,
Recruitment Team
"""

    return subject, body
