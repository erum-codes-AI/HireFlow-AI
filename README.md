<div align="center">

# 🚀 HireFlow AI
### Intelligent Applicant Tracking System (ATS) & Smart Job Portal 

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)
![Google Gemini](https://img.shields.io/badge/Google%20Gemini-8E75B2?style=for-the-badge&logo=google%20gemini&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)

*Automating candidate screening, resume parsing, and job matching with Generative AI.*

[🌐 Live Demo](#-live-demo) • [✨ Key Features](#-key-features) • [🛠️ Tech Stack](#-tech-stack--ai-architecture) • [💻 Run Locally](#-getting-started-local-setup)
</div>

---

## 📌 Project Overview
Our AI and Data Science project, **HireFlow AI**, is an AI-powered job portal designed as an intelligent **Applicant Tracking System (ATS)** that automates candidate screening, resume parsing, and job matching.

### ❗ Problem Statement
Traditional ATS platforms struggle when high volumes of candidates apply for each role, generating massive amounts of unstructured resume data. Manually reviewing, comparing, and shortlisting these applications demands excessive time, effort, and resources.

### 💡 Solution
To solve this, we engineered an LLM-powered ATS built with two dedicated portals:

* 🧑‍💼 **Admin (Recruiter) Portal:** Enables hiring administrators to create and manage job postings, automatically parse and evaluate incoming resumes, view structured ATS match scores and skill-gap analyses, shortlist top candidates, schedule interviews, and send automated email notifications.
* 👩‍💻 **Candidate (Careers) Portal:** Allows job seekers to browse available openings, receive AI-driven job recommendations matched directly to their uploaded resume, and submit applications seamlessly.

---

## 🛠️ Tech Stack & AI Architecture

| Layer | Technologies Used | Purpose |
| :--- | :--- | :--- |
| 🤖 **AI & LLM Engine** | **Google Gemini**, **LangChain** | Intelligent candidate scoring, fit analysis, skill-gap evaluation & structured JSON output parsing |
| 📄 **NLP & Parsing** | **PyMuPDF (`fitz`)**, **python-docx** | Automated text extraction from uploaded `.pdf` and `.docx` resumes |
| 🗄️ **Backend & Database** | **Python**, **Supabase (PostgreSQL)** | Relational storage for jobs, applications, candidate profiles & interview schedules |
| 🔐 **Cloud Storage** | **Supabase Private Storage** | Secure cloud resume hosting with signed preview & download links |
| 🎨 **Frontend & UI** | **Streamlit**, Custom CSS | Multi-page web app with responsive Recruiter & Candidate workflows |

---

## ✨ Key Features

* ⚡ **Automated Resume Parsing** — Extracts structured text from `.pdf` and `.docx` resumes instantly.
* 🎯 **AI ATS Match Scoring** — Evaluates candidate resumes against job descriptions and assigns a match score with clear reasoning.
* 🔍 **Skill-Gap Analysis** — Highlights matched skills and missing requirements for each applicant.
* 🤝 **Smart Job Recommendations** — Matches candidates to the most relevant open roles based on their uploaded resume.
* 📅 **End-to-End Hiring Workflow** — Includes candidate shortlisting, interview scheduling, and automated email notifications.
* 🔒 **Cloud Storage & Security** — Stores resumes securely in Supabase Private Storage with signed preview/download links.

---

## 🌐 Live Demo
- Deployed on **Streamlit Community Cloud** — **[HireFlow AI Live App](https://hireflow-ai-project.streamlit.app/)**

---

## 📁 Project Structure 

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

## 🚀 Getting Started (Local Setup)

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

## ☁️ Deploying to Streamlit Community Cloud

1. Fork or push this repository to your own GitHub account.
2. Visit [share.streamlit.io](https://share.streamlit.io/) and click **Create app**.
3. Select **your forked/cloned repository** (e.g., `your-username/HireFlow-AI`), branch **`main`**, and main file **`app.py`** (Python **3.12** recommended).
4. Under **Advanced settings → Secrets**, paste:
   ```toml
   GOOGLE_API_KEY = "your_google_gemini_api_key"
   SUPABASE_URL = "[https://your-project-ref.supabase.co](https://your-project-ref.supabase.co)"
   SUPABASE_KEY = "your_supabase_api_key"
   
5. Click **Deploy**.

---

## ⚠️ Disclaimer

Automated skill-fit labels and AI evaluations are estimates designed to assist candidates and recruiters. They do not guarantee shortlisting, interviews, or job offers.

---
