import hashlib
import hmac
import json
import os
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()

# Kept for backward compatibility if any file imports DB_PATH
DB_PATH = "supabase"
RESUME_BUCKET = "resumes"


def _get_secret(key: str, default: str = "") -> str:
    val = os.getenv(key)
    if val:
        return val
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default


@st.cache_resource
def get_supabase() -> Client:
    url = _get_secret("SUPABASE_URL")
    key = _get_secret("SUPABASE_KEY")
    if not url or not key:
        raise ValueError("Missing SUPABASE_URL or SUPABASE_KEY in .env or Streamlit secrets.")
    return create_client(url, key)


supabase: Client = get_supabase()


# ==========================================================
# PASSWORD HASHING (STDLIB ONLY)
# ==========================================================
def _hash_password(password: str, salt: str = None) -> str:
    salt = salt or os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return hmac.compare_digest(dk.hex(), expected_hex)


def create_database():
    """Seeds default recruiter account in Supabase once per session."""
    if st.session_state.get("_db_initialized"):
        return

    res = supabase.table("users").select("id", count="exact").limit(1).execute()
    if (res.count or 0) == 0:
        default_email = _get_secret("RECRUITER_EMAIL", "admin@hireflow.ai").strip().lower()
        default_password = _get_secret("RECRUITER_PASSWORD", "admin123")
        supabase.table("users").insert({
            "email": default_email,
            "password_hash": _hash_password(default_password),
            "full_name": "Admin Recruiter",
            "role": "recruiter",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }).execute()

    st.session_state["_db_initialized"] = True


# ==========================================================
# STORAGE HELPERS (PRIVATE SUPABASE BUCKET)
# ==========================================================
def upload_resume_to_storage(local_path: str) -> str:
    """Uploads a local PDF/DOCX resume to the private 'resumes' Supabase Storage bucket."""
    if not local_path or not os.path.exists(local_path):
        return local_path or ""

    filename = os.path.basename(local_path)
    storage_path = f"resumes/{filename}"
    content_type = (
        "application/pdf"
        if filename.lower().endswith(".pdf")
        else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )

    try:
        with open(local_path, "rb") as f:
            supabase.storage.from_(RESUME_BUCKET).upload(
                path=storage_path,
                file=f.read(),
                file_options={"content-type": content_type, "upsert": "true"},
            )
        return storage_path
    except Exception:
        # Fallback to local path so candidate saving never fails if storage has an issue
        return local_path


def get_resume_signed_url(storage_path: str, expires_in: int = 3600) -> str:
    """Generates a temporary signed URL for a resume stored in the private bucket."""
    if not storage_path or storage_path.startswith("uploads/"):
        return ""
    try:
        res = supabase.storage.from_(RESUME_BUCKET).create_signed_url(storage_path, expires_in)
        return res.get("signedURL") or res.get("signedUrl") or ""
    except Exception:
        return ""


# ==========================================================
# AUTH FUNCTIONS
# ==========================================================
def verify_recruiter_login(email: str, password: str):
    """Returns user dict if credentials are valid, else None."""
    res = (
        supabase.table("users")
        .select("id, email, password_hash, full_name, role")
        .eq("email", email.strip().lower())
        .limit(1)
        .execute()
    )
    if not res.data:
        return None
    row = res.data[0]
    if _verify_password(password, row["password_hash"]):
        return {
            "id": row["id"],
            "email": row["email"],
            "full_name": row["full_name"],
            "role": row["role"],
        }
    return None


# ==========================================================
# JOB FUNCTIONS
# ==========================================================
def create_job(title, description, department="", status="Open"):
    res = supabase.table("jobs").insert({
        "title": title.strip(),
        "department": department.strip(),
        "description": description.strip(),
        "status": status,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }).execute()
    return res.data[0]["id"] if res.data else None


def get_all_jobs():
    res = (
        supabase.table("jobs")
        .select("id, title, department, description, status, created_at")
        .order("id", desc=True)
        .execute()
    )
    return [
        (r["id"], r["title"], r.get("department", ""), r["description"], r.get("status", "Open"), r.get("created_at", ""))
        for r in (res.data or [])
    ]


def get_job_by_id(job_id):
    res = (
        supabase.table("jobs")
        .select("id, title, department, description, status, created_at")
        .eq("id", job_id)
        .limit(1)
        .execute()
    )
    if not res.data:
        return None
    r = res.data[0]
    return (r["id"], r["title"], r.get("department", ""), r["description"], r.get("status", "Open"), r.get("created_at", ""))


def update_job_status(job_id, status):
    supabase.table("jobs").update({"status": status}).eq("id", job_id).execute()


def update_job(job_id, title, description, department=""):
    supabase.table("jobs").update({
        "title": title.strip(),
        "department": department.strip(),
        "description": description.strip(),
    }).eq("id", job_id).execute()


def delete_job(job_id):
    supabase.table("candidates").update({"job_id": None}).eq("job_id", job_id).execute()
    supabase.table("jobs").delete().eq("id", job_id).execute()


# ==========================================================
# CANDIDATE FUNCTIONS
# ==========================================================
def save_candidate(
    candidate,
    match_result,
    resume_path,
    job_id=None,
    source="recruiter_upload",
    is_reviewed=None,
):
    score = int(match_result.get("match_score", 0))
    if score >= 80:
        recommendation = "Shortlisted"
    elif score >= 60:
        recommendation = "Manual Review"
    else:
        recommendation = "Rejected"

    ai_summary = (
        match_result.get("recommendation")
        or match_result.get("ai_summary")
        or match_result.get("explanation")
        or match_result.get("summary")
        or ""
    )

    email = (candidate.get("email") or "").strip()

    if is_reviewed is None:
        is_reviewed = 0 if source == "candidate_portal" else 1

    # Upload actual PDF/DOCX file to private Supabase Storage bucket
    stored_resume_path = upload_resume_to_storage(resume_path)

    res = supabase.table("candidates").insert({
        "name": candidate.get("candidate_name"),
        "email": email,
        "phone": candidate.get("phone"),
        "location": candidate.get("location"),
        "experience": candidate.get("experience"),
        "score": score,
        "recommendation": recommendation,
        "ai_summary": ai_summary,
        "resume_path": stored_resume_path,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "job_id": job_id,
        "candidate_json": json.dumps(candidate),
        "match_json": json.dumps(match_result),
        "source": source,
        "is_reviewed": int(is_reviewed),
    }).execute()

    return res.data[0]["id"] if res.data else None


def get_all_candidates():
    res = supabase.table("candidates").select("*").order("id", desc=True).execute()
    rows = res.data or []
    return [tuple(r.values()) for r in rows]


def get_candidates_by_job(job_id=None):
    """Return candidates as dicts (safe against column order changes)."""
    query = supabase.table("candidates").select("*")
    if job_id is not None:
        query = query.eq("job_id", job_id)
    res = query.order("score", desc=True).order("id", desc=True).execute()
    return res.data or []


def get_candidate_by_id(candidate_id):
    res = supabase.table("candidates").select("*").eq("id", candidate_id).limit(1).execute()
    return res.data[0] if res.data else None


def get_unreviewed_count():
    res = (
        supabase.table("candidates")
        .select("id", count="exact")
        .eq("is_reviewed", 0)
        .execute()
    )
    return res.count or 0


def mark_candidate_reviewed(candidate_id):
    supabase.table("candidates").update({"is_reviewed": 1}).eq("id", candidate_id).execute()


def update_candidate_status(candidate_id, new_status):
    supabase.table("candidates").update({"recommendation": new_status}).eq("id", candidate_id).execute()


def delete_candidate(candidate_id):
    supabase.table("candidates").delete().eq("id", candidate_id).execute()


def search_candidate(keyword):
    pattern = f"%{keyword}%"
    res = (
        supabase.table("candidates")
        .select("*")
        .or_(f"name.ilike.{pattern},email.ilike.{pattern}")
        .execute()
    )
    return res.data or []


# ==========================================================
# INTERVIEW HELPERS
# ==========================================================
def init_interviews_table():
    """Table is already created in Supabase SQL Editor."""
    pass


def schedule_interview(candidate_id, interview_date, interview_time, interviewer, mode, meeting_link, notes):
    supabase.table("interviews").insert({
        "candidate_id": candidate_id,
        "interview_date": str(interview_date),
        "interview_time": str(interview_time),
        "interviewer": interviewer.strip(),
        "mode": mode,
        "meeting_link": meeting_link.strip(),
        "notes": notes.strip(),
    }).execute()


def get_all_interviews():
    res = (
        supabase.table("interviews")
        .select("*")
        .order("interview_date", desc=False)
        .order("interview_time", desc=False)
        .execute()
    )
    interviews = res.data or []
    if not interviews:
        return []

    cand_map = {c["id"]: c for c in get_candidates_by_job(job_id=None)}
    job_map = {j[0]: j[1] for j in get_all_jobs()}

    results = []
    for i in interviews:
        c = cand_map.get(i["candidate_id"], {})
        results.append({
            "interview_id": i["id"],
            "candidate_id": i["candidate_id"],
            "interview_date": i["interview_date"],
            "interview_time": i["interview_time"],
            "interviewer": i.get("interviewer", ""),
            "mode": i.get("mode", ""),
            "meeting_link": i.get("meeting_link", ""),
            "notes": i.get("notes", ""),
            "candidate_name": c.get("name"),
            "candidate_email": c.get("email"),
            "candidate_score": c.get("score"),
            "candidate_status": c.get("recommendation"),
            "job_title": job_map.get(c.get("job_id")),
        })
    return results


def delete_interview(interview_id):
    supabase.table("interviews").delete().eq("id", interview_id).execute()