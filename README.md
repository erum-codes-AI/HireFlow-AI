<div align="center">

# HireFlow AI

**An end-to-end AI Resume Screening & Applicant Tracking System (ATS)**

Built with **Streamlit**, **Google Gemini**, **LangChain**, and **Supabase**

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://hireflow-ai-project.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Supabase](https://img.shields.io/badge/Supabase-Database%20%26%20Storage-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)](https://supabase.com/)
[![Gemini](https://img.shields.io/badge/Google%20Gemini-AI-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)

[**Explore Live App »**](https://hireflow-ai-project.streamlit.app/)

</div>

---

## Overview

**HireFlow AI** streamlines the recruitment workflow from both sides—giving **candidates** a frictionless careers portal to match their resume against open roles, and giving **recruiters** an AI-assisted dashboard to parse, evaluate, schedule, and manage applicants in one place.

Instead of relying on ephemeral local files, resumes are stored permanently in a **private Supabase Storage bucket (`resumes`)** and accessed securely via signed URLs.

---

## Key Features

| Module | File | What It Does |
| :--- | :--- | :--- |
| **Careers Portal** | `pages/5_careers.py` | Public-facing job board where candidates browse/filter roles, upload a PDF/DOCX resume once, and get AI-sorted skill-fit estimates without creating an account. |
| **Jobs Management** | `pages/0_Jobs_Management.py` | Create, edit, and manage open job postings backed by Supabase PostgreSQL. |
| **Recruiter Dashboard** | `pages/1_Recruiter_Dashboard.py` | Review AI evaluations, override hiring decisions, and preview or download resumes directly from private Supabase Storage. |
| **Interview Scheduler** | `pages/2_Interview_Scheduler.py` | Organize and manage candidate interview slots. |
| **Email Notifications** | `pages/3_Email_Notification.py` | Send candidate status updates and interview communications. |
| **Analytics** | `pages/4_Analytics.py` | Track pipeline metrics, applicant volumes, and screening insights. |
| **Screening Engine** | `screen_app.py` | Core resume parsing (PyMuPDF & `python-docx`) and Gemini-powered job-description matching. |

---

## Tech Stack

- **Frontend / Web App:** Streamlit
- **AI / LLM:** Google Gemini (`google-genai`, `langchain-google-genai`, `langchain`)
- **Database & Storage:** Supabase (PostgreSQL + Private Storage bucket `resumes`)
- **Document Parsing:** PyMuPDF (`pymupdf`), `python-docx`
- **Data & Visualization:** Pandas, Plotly, Altair, Matplotlib

---

## Project Structure

```text
HireFlow-AI/
├── .streamlit/
│   └── config.toml                 # Streamlit theme & UI config
├── docs/                           # Architecture, API, Database & Workflow docs
├── pages/
│   ├── 0_Jobs_Management.py        # Create & manage job openings
│   ├── 1_Recruiter_Dashboard.py    # Candidate review & resume preview
│   ├── 2_Interview_Scheduler.py    # Interview scheduling
│   ├── 3_Email_Notification.py     # Email notifications
│   ├── 4_Analytics.py              # Recruitment analytics
│   └── 5_careers.py                # Public careers & matching portal
├── utils/
│   ├── docx_parser.py
│   ├── email_sender.py
│   ├── jd_matcher.py
│   ├── logger.py
│   ├── pdf_parser.py
│   ├── resume_parser.py
│   ├── scheduler.py
│   ├── ui_theme.py
│   └── validator.py
├── app.py                          # Main entry point
├── database.py                     # Supabase DB & Storage helpers
├── prompts.py                      # LLM prompt templates
├── screen_app.py                   # Core AI screening logic
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variable template
├── .gitignore
└── LICENSE                         # MIT License
```

---

## Getting Started (Local Setup)

### 1. Clone the repository
```bash
git clone https://github.com/erum-codes-AI/HireFlow-AI.git
cd HireFlow-AI
```

### 2. Create & activate a virtual environment
```bash
python -m venv venv
```
- **Windows (CMD):** `venv\Scripts\activate`
- **macOS / Linux:** `source venv/bin/activate`

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Supabase
1. Create a project at [supabase.com](https://supabase.com/).
2. In **Project Settings → API**, copy your **Project URL** (`https://<project-ref>.supabase.co`) and **API Key**.
3. In **Storage**, create a **private** bucket named **`resumes`**.
4. Set up the database tables following `docs/Database.md` and `database.py`.

### 5. Set environment variables
Copy `.env.example` to `.env`:
```bash
copy .env.example .env      # Windows
# cp .env.example .env      # macOS / Linux
```

Add your keys to `.env`:
```env
GOOGLE_API_KEY="your_google_gemini_api_key"
SUPABASE_URL="https://your-project-ref.supabase.co"
SUPABASE_KEY="your_supabase_api_key"
```

### 6. Run the app
```bash
streamlit run app.py
```
Open **`http://localhost:8501`** in your browser.

---

## Deploying to Streamlit Community Cloud

1. Push this repository to GitHub.
2. Visit [share.streamlit.io](https://share.streamlit.io/) and click **Create app**.
3. Select repository **`erum-codes-AI/HireFlow-AI`**, branch **`main`**, and main file **`app.py`** (Python **3.12** recommended).
4. Under **Advanced settings → Secrets**, paste:
   ```toml
   GOOGLE_API_KEY = "your_google_gemini_api_key"
   SUPABASE_URL = "https://your-project-ref.supabase.co"
   SUPABASE_KEY = "your_supabase_api_key"
   ```
5. Click **Deploy**.

---

## Disclaimer

Automated skill-fit labels and AI evaluations are estimates designed to assist candidates and recruiters. They do not guarantee shortlisting, interviews, or job offers.

---
