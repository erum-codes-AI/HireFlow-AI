import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

from database import create_database, get_all_candidates, get_all_jobs, get_candidates_by_job
from utils.ui_theme import apply_modern_ui

create_database()
apply_modern_ui("Explore applicant volume, hiring status, and score trends.")

# ==========================================================
# CHART HELPERS (CLEAN, TRANSPARENT MATPLOTLIB STYLE)
# ==========================================================
STATUS_COLORS = {
    "Shortlisted": "#22c55e",   # Green
    "Manual Review": "#f59e0b", # Amber
    "Rejected": "#ef4444",      # Red
}


def plot_horizontal_bars(labels, values, color="#3b82f6", suffix="", max_limit=None):
    fig, ax = plt.subplots(figsize=(6.2, max(2.8, len(labels) * 0.72)))
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")

    bars = ax.barh(labels, values, color=color, height=0.52, edgecolor="none")

    top = max_limit if max_limit is not None else max(max(values, default=1), 1)
    for bar, val in zip(bars, values):
        label_txt = f"{val}{suffix}"
        ax.text(
            val + (top * 0.03),
            bar.get_y() + bar.get_height() / 2,
            label_txt,
            va="center",
            ha="left",
            fontsize=9.5,
            fontweight="bold",
            color="#0f172a",
        )

    ax.set_xlim(0, top * 1.22)
    if not suffix:
        ax.xaxis.set_major_locator(plt.MaxNLocator(integer=True))

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#cbd5e1")
    ax.spines["bottom"].set_color("#cbd5e1")
    ax.tick_params(axis="y", labelsize=9.5, colors="#1e293b")
    ax.tick_params(axis="x", labelsize=8.5, colors="#64748b")
    ax.grid(axis="x", linestyle="--", alpha=0.35, color="#cbd5e1")
    ax.set_axisbelow(True)

    plt.tight_layout()
    return fig


def plot_donut(data_dict, color_map=None, center_label="Total"):
    filtered = {k: int(v) for k, v in data_dict.items() if v > 0}

    fig, ax = plt.subplots(figsize=(5.2, 3.8))
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")

    if not filtered:
        ax.text(0.5, 0.5, "No data", ha="center", va="center", color="#64748b", fontsize=11)
        ax.axis("off")
        return fig

    labels = list(filtered.keys())
    values = list(filtered.values())
    default_palette = ["#3b82f6", "#8b5cf6", "#06b6d4", "#10b981", "#f59e0b"]
    colors = [
        (color_map.get(k) if color_map else None) or default_palette[i % len(default_palette)]
        for i, k in enumerate(labels)
    ]
    total = sum(values)

    wedges, texts, autotexts = ax.pie(
        values,
        labels=labels,
        colors=colors,
        autopct=lambda pct: f"{int(round(pct * total / 100))}\n({pct:.0f}%)",
        startangle=90,
        pctdistance=0.76,
        wedgeprops=dict(width=0.45, edgecolor="white", linewidth=2),
        textprops=dict(color="#1e293b", fontsize=9.5, fontweight="bold"),
    )
    for autotext in autotexts:
        autotext.set_color("#ffffff")
        autotext.set_fontsize(8.5)
        autotext.set_fontweight("bold")

    ax.text(0, 0.06, f"{total}", ha="center", va="center", fontsize=20, fontweight="bold", color="#0f172a")
    ax.text(0, -0.17, center_label, ha="center", va="center", fontsize=9, color="#64748b")

    ax.axis("equal")
    plt.tight_layout()
    return fig


def plot_score_ranges(score_series):
    bins = [0, 40, 60, 80, 101]
    labels = ["0–39%", "40–59%", "60–79%", "80–100%"]
    colors = ["#ef4444", "#f97316", "#f59e0b", "#22c55e"]

    counts = (
        pd.cut(score_series, bins=bins, labels=labels, right=False)
        .value_counts()
        .reindex(labels, fill_value=0)
    )

    fig, ax = plt.subplots(figsize=(5.8, 3.6))
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")

    bars = ax.bar(labels, counts.values, color=colors, width=0.58, edgecolor="none")
    max_val = max(int(counts.values.max()), 1)

    for bar in bars:
        height = int(bar.get_height())
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            height + (max_val * 0.04),
            str(height),
            ha="center",
            va="bottom",
            fontweight="bold",
            fontsize=10,
            color="#0f172a",
        )

    ax.set_ylim(0, max_val * 1.25)
    ax.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.set_ylabel("Candidates", fontsize=9.5, color="#475569")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#cbd5e1")
    ax.spines["bottom"].set_color("#cbd5e1")
    ax.tick_params(axis="x", labelsize=9.5, colors="#1e293b")
    ax.tick_params(axis="y", labelsize=8.5, colors="#64748b")
    ax.grid(axis="y", linestyle="--", alpha=0.35, color="#cbd5e1")
    ax.set_axisbelow(True)

    plt.tight_layout()
    return fig


# ==========================================================
# PAGE HEADER & DATA LOADING
# ==========================================================
st.title("📊 Hiring Analytics")
st.caption("Applicant volume by job role, status breakdown, and score insights.")

jobs = get_all_jobs()
candidates = get_all_candidates()

if not candidates:
    st.info("No candidate data yet. Screen a resume or receive an application from the Careers Portal to see analytics.")
    st.stop()

job_map = {j[0]: j[1] for j in jobs}
open_jobs_count = sum(1 for j in jobs if j[4] == "Open")

rows = get_candidates_by_job(job_id=None)
df = pd.DataFrame(rows)
if not df.empty:
    df = df[["job_id", "score", "recommendation", "source"]]

df["job_title"] = df["job_id"].map(job_map).fillna("Unassigned / Legacy")
df["status"] = df["recommendation"].fillna("Manual Review")
df["source_clean"] = df["source"].fillna("Recruiter Screened").replace("", "Recruiter Screened")
df["score"] = pd.to_numeric(df["score"], errors="coerce").fillna(0)

# ==========================================================
# JOB FILTER DROPDOWN
# ==========================================================
job_options = ["All Jobs (Overview)"] + sorted(df["job_title"].unique().tolist())
selected_job = st.selectbox("Filter Analytics by Job Position", job_options)

if selected_job != "All Jobs (Overview)":
    filtered_df = df[df["job_title"] == selected_job]
    st.caption(f"Showing analytics for **{selected_job}**")
else:
    filtered_df = df

# ==========================================================
# TOP KPI METRICS
# ==========================================================
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Candidates", len(filtered_df))
k2.metric("Open Jobs", open_jobs_count if selected_job == "All Jobs (Overview)" else 1)
k3.metric("Shortlisted", int((filtered_df["status"] == "Shortlisted").sum()))
k4.metric(
    "Avg Match Score",
    f"{round(filtered_df['score'].mean(), 1)}%" if len(filtered_df) > 0 else "0%",
)

st.divider()

if filtered_df.empty:
    st.info("No candidates found for this selection.")
    st.stop()

# ==========================================================
# TABS
# ==========================================================
tab_overview, tab_scores, tab_table = st.tabs([
    "📊 Overview",
    "🎯 Score Distribution",
    "📋 Detailed Breakdown",
])

# ----------------------------------------------------------
# TAB 1: OVERVIEW
# ----------------------------------------------------------
with tab_overview:
    status_counts = {
        "Shortlisted": int((filtered_df["status"] == "Shortlisted").sum()),
        "Manual Review": int((filtered_df["status"] == "Manual Review").sum()),
        "Rejected": int((filtered_df["status"] == "Rejected").sum()),
    }

    if selected_job == "All Jobs (Overview)":
        c1, c2 = st.columns([1.15, 1])

        with c1:
            with st.container(border=True):
                st.subheader("👥 Candidates per Job")
                job_counts = filtered_df["job_title"].value_counts().sort_values(ascending=True)
                fig_jobs = plot_horizontal_bars(
                    labels=job_counts.index.tolist(),
                    values=job_counts.values.tolist(),
                    color="#3b82f6",
                )
                st.pyplot(fig_jobs, use_container_width=True)
                plt.close(fig_jobs)

        with c2:
            with st.container(border=True):
                st.subheader("📌 Candidate Status Breakdown")
                fig_status = plot_donut(status_counts, color_map=STATUS_COLORS, center_label="Applicants")
                st.pyplot(fig_status, use_container_width=True)
                plt.close(fig_status)
    else:
        c1, c2 = st.columns(2)

        with c1:
            with st.container(border=True):
                st.subheader(f"📌 Status Breakdown")
                fig_status = plot_donut(status_counts, color_map=STATUS_COLORS, center_label="Applicants")
                st.pyplot(fig_status, use_container_width=True)
                plt.close(fig_status)

        with c2:
            with st.container(border=True):
                st.subheader("📥 Application Source")
                source_counts = filtered_df["source_clean"].value_counts().to_dict()
                fig_src = plot_donut(
                    source_counts,
                    color_map={"Careers Portal": "#0ea5e9", "Recruiter Screened": "#6366f1"},
                    center_label="Sources",
                )
                st.pyplot(fig_src, use_container_width=True)
                plt.close(fig_src)

# ----------------------------------------------------------
# TAB 2: SCORE DISTRIBUTION
# ----------------------------------------------------------
with tab_scores:
    s1, s2 = st.columns(2)

    with s1:
        with st.container(border=True):
            st.subheader("🎯 Average Score by Job")
            avg_by_job = (
                filtered_df.groupby("job_title")["score"]
                .mean()
                .round(1)
                .sort_values(ascending=True)
            )
            fig_avg = plot_horizontal_bars(
                labels=avg_by_job.index.tolist(),
                values=avg_by_job.values.tolist(),
                color="#0ea5e9",
                suffix="%",
                max_limit=100,
            )
            st.pyplot(fig_avg, use_container_width=True)
            plt.close(fig_avg)

    with s2:
        with st.container(border=True):
            st.subheader("📈 Score Ranges")
            fig_ranges = plot_score_ranges(filtered_df["score"])
            st.pyplot(fig_ranges, use_container_width=True)
            plt.close(fig_ranges)

# ----------------------------------------------------------
# TAB 3: DETAILED BREAKDOWN TABLE
# ----------------------------------------------------------
with tab_table:
    with st.container(border=True):
        st.subheader("📋 Summary by Job Position")
        summary = (
            filtered_df.groupby("job_title")
            .agg(
                Total_Applicants=("score", "count"),
                Shortlisted=("status", lambda s: int((s == "Shortlisted").sum())),
                Manual_Review=("status", lambda s: int((s == "Manual Review").sum())),
                Rejected=("status", lambda s: int((s == "Rejected").sum())),
                Avg_Score=("score", lambda s: round(s.mean(), 1)),
            )
            .reset_index()
            .rename(columns={
                "job_title": "Job Position",
                "Total_Applicants": "Total Applicants",
                "Manual_Review": "Manual Review",
                "Avg_Score": "Avg Score (%)",
            })
        )
        st.dataframe(summary, use_container_width=True, hide_index=True)
