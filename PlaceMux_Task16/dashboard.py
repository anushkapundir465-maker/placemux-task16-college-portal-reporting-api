"""
dashboard.py
------------
Main Streamlit UI for the PlaceMux College Dashboard (Phase 2, Task 16).

Renders:
    - Header / branding
    - Interactive sidebar filters
    - Executive KPI cards
    - Chart suite (funnel, department, company, package, trend, scatter,
      status pie, top recruiters)
    - Trust Layer panel
    - Dry Run Verification panel
    - Reporting API explorer (mock JSON endpoints)
    - Export (CSV / Excel) controls

This module is imported and invoked by app.py.
"""

from __future__ import annotations

import json

import pandas as pd
import plotly.express as px
import streamlit as st

import analytics
import reporting_api
import utils
import verification

PRIMARY_COLOR = "#1F4E79"      # deep business blue
ACCENT_COLOR = "#2E86AB"       # lighter blue accent
SUCCESS_COLOR = "#2E7D32"      # green
WARNING_COLOR = "#C77700"      # amber
DANGER_COLOR = "#B00020"       # red
CHART_COLOR_SEQUENCE = [
    "#1F4E79", "#2E86AB", "#5DA9E9", "#8FC1E3", "#2E7D32",
    "#88B04B", "#C77700", "#E1B12C", "#B00020", "#7D5BA6",
]


# ==========================================================================
# PAGE CONFIG & STYLE
# ==========================================================================
def configure_page() -> None:
    st.set_page_config(
        page_title="PlaceMux | College Placement Dashboard",
        page_icon="🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.markdown(
        f"""
        <style>
        .main {{ background-color: #F5F8FA; }}
        .kpi-card {{
            background: white;
            border-radius: 14px;
            padding: 18px 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.06);
            border-left: 6px solid {PRIMARY_COLOR};
        }}
        .kpi-title {{
            font-size: 0.85rem;
            color: #5A6B7B;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            margin-bottom: 6px;
        }}
        .kpi-value {{
            font-size: 1.9rem;
            font-weight: 800;
            color: {PRIMARY_COLOR};
        }}
        .section-header {{
            font-size: 1.25rem;
            font-weight: 700;
            color: {PRIMARY_COLOR};
            margin-top: 1.4rem;
            margin-bottom: 0.6rem;
            border-bottom: 2px solid #E3ECF2;
            padding-bottom: 6px;
        }}
        .badge-pass {{
            background-color: {SUCCESS_COLOR}; color: white; padding: 3px 10px;
            border-radius: 999px; font-size: 0.78rem; font-weight: 700;
        }}
        .badge-warn {{
            background-color: {WARNING_COLOR}; color: white; padding: 3px 10px;
            border-radius: 999px; font-size: 0.78rem; font-weight: 700;
        }}
        .badge-fail {{
            background-color: {DANGER_COLOR}; color: white; padding: 3px 10px;
            border-radius: 999px; font-size: 0.78rem; font-weight: 700;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header() -> None:
    col1, col2 = st.columns([0.08, 0.92])
    with col1:
        st.markdown("### 🎓")
    with col2:
        st.markdown(
            f"<h1 style='color:{PRIMARY_COLOR}; margin-bottom:0;'>PlaceMux — College Placement Dashboard</h1>"
            f"<p style='color:#5A6B7B; margin-top:2px;'>Phase 2 · Task 16 — College Portal &amp; Reporting API Foundations</p>",
            unsafe_allow_html=True,
        )
    st.divider()


# ==========================================================================
# KPI CARDS
# ==========================================================================
def render_kpis(df: pd.DataFrame) -> None:
    kpis = analytics.compute_kpis(df)

    st.markdown("<div class='section-header'>📊 Executive KPI Summary</div>", unsafe_allow_html=True)

    cols = st.columns(6)
    cards = [
        ("Total Students", utils.fmt_int(kpis["total_students"]), "👥"),
        ("Eligible Students", utils.fmt_int(kpis["eligible_students"]), "✅"),
        ("Placed Students", utils.fmt_int(kpis["placed_students"]), "🎯"),
        ("Placement Rate", utils.fmt_pct(kpis["placement_rate"]), "📈"),
        ("Average Package", utils.fmt_lpa(kpis["average_package"]), "💰"),
        ("Highest Package", utils.fmt_lpa(kpis["highest_package"]), "🏆"),
    ]
    for col, (title, value, icon) in zip(cols, cards):
        with col:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-title">{icon} {title}</div>
                    <div class="kpi-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    if kpis["total_students"] == 0:
        st.info("No records match the current filters. KPI cards show zero-state values.")
    elif kpis["placed_students"] == 0:
        st.warning("No placements recorded for the current filter selection — placement-dependent charts will show an empty state.")


# ==========================================================================
# SIDEBAR FILTERS
# ==========================================================================
def render_sidebar_filters(df: pd.DataFrame) -> dict:
    st.sidebar.markdown("## 🔎 Filters")

    if df.empty:
        st.sidebar.info("Dataset is empty — filters are disabled.")
        return {"colleges": [], "departments": [], "grad_years": [], "statuses": [], "companies": []}

    colleges = st.sidebar.multiselect("College", options=utils.safe_unique(df, "College"))
    departments = st.sidebar.multiselect("Department", options=utils.safe_unique(df, "Department"))
    grad_years = st.sidebar.multiselect("Graduation Year", options=utils.safe_unique(df, "Graduation Year"))
    statuses = st.sidebar.multiselect("Placement Status", options=utils.safe_unique(df, "Placement Status"))
    companies = st.sidebar.multiselect("Company", options=utils.safe_unique(df, "Company"))

    st.sidebar.markdown("---")
    if st.sidebar.button("🔄 Refresh Data", use_container_width=True):
        utils.reload_dataset()
        st.rerun()

    st.sidebar.caption(f"Dataset last loaded with {len(df):,} raw records.")

    return {
        "colleges": colleges,
        "departments": departments,
        "grad_years": grad_years,
        "statuses": statuses,
        "companies": companies,
    }


# ==========================================================================
# CHARTS
# ==========================================================================
def _empty_chart_placeholder(message: str) -> None:
    st.info(f"📭 {message}")


def render_charts(df: pd.DataFrame) -> None:
    st.markdown("<div class='section-header'>📈 Placement Analytics</div>", unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs(
        ["Funnel & Departments", "Companies & Recruiters", "Package Analysis", "Trends & Status"]
    )

    # ---------------- Tab 1: Funnel & Department ----------------
    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Placement Funnel")
            funnel_df = analytics.placement_funnel(df)
            if funnel_df["Count"].sum() == 0:
                _empty_chart_placeholder("No data available for the placement funnel.")
            else:
                fig = px.funnel(
                    funnel_df, x="Count", y="Stage",
                    color="Stage", color_discrete_sequence=CHART_COLOR_SEQUENCE,
                )
                fig.update_layout(showlegend=False, margin=dict(t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)

        with c2:
            st.subheader("Department-wise Placement Analysis")
            dept_df = analytics.department_placement_analysis(df)
            if dept_df.empty:
                _empty_chart_placeholder("No department data available.")
            else:
                fig = px.bar(
                    dept_df, x="Department", y="Placement Rate", color="Placement Rate",
                    color_continuous_scale=[ACCENT_COLOR, PRIMARY_COLOR],
                    text="Placement Rate",
                )
                fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                fig.update_layout(xaxis_tickangle=-35, margin=dict(t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)

    # ---------------- Tab 2: Company & Recruiters ----------------
    with tab2:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Company-wise Hiring")
            company_df = analytics.company_wise_hiring(df, top_n=15)
            if company_df.empty:
                _empty_chart_placeholder("No placements recorded — no company hiring data to show.")
            else:
                fig = px.bar(
                    company_df.sort_values("Hires"), x="Hires", y="Company", orientation="h",
                    color="Hires", color_continuous_scale=[ACCENT_COLOR, PRIMARY_COLOR],
                )
                fig.update_layout(margin=dict(t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)

        with c2:
            st.subheader("Top Recruiters")
            recruiters_df = analytics.top_recruiters(df, top_n=10)
            if recruiters_df.empty:
                _empty_chart_placeholder("No recruiter data available.")
            else:
                fig = px.bar(
                    recruiters_df.sort_values("Placements Facilitated"),
                    x="Placements Facilitated", y="Recruiter", orientation="h",
                    color="Placements Facilitated", color_continuous_scale=[ACCENT_COLOR, PRIMARY_COLOR],
                )
                fig.update_layout(margin=dict(t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)

    # ---------------- Tab 3: Package Analysis ----------------
    with tab3:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Average Package by Department")
            avg_pkg_df = analytics.average_package_by_department(df)
            if avg_pkg_df.empty:
                _empty_chart_placeholder("No placed students with package data available.")
            else:
                fig = px.bar(
                    avg_pkg_df, x="Department", y="Average Package", color="Average Package",
                    color_continuous_scale=[ACCENT_COLOR, PRIMARY_COLOR], text="Average Package",
                )
                fig.update_traces(texttemplate="₹%{text:.1f}L", textposition="outside")
                fig.update_layout(xaxis_tickangle=-35, margin=dict(t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)

        with c2:
            st.subheader("CGPA vs Package")
            scatter_df = analytics.cgpa_vs_package(df)
            if scatter_df.empty:
                _empty_chart_placeholder("No placed students with both CGPA and package data.")
            else:
                fig = px.scatter(
                    scatter_df, x="CGPA", y="Package", color="Department",
                    hover_data=["Student Name", "Company"],
                    color_discrete_sequence=CHART_COLOR_SEQUENCE,
                )
                fig.update_layout(margin=dict(t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)

    # ---------------- Tab 4: Trends & Status ----------------
    with tab4:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Monthly Placement Trend")
            trend_df = analytics.monthly_placement_trend(df)
            if trend_df.empty:
                _empty_chart_placeholder("No offer-date data available for a trend line.")
            else:
                fig = px.line(
                    trend_df, x="Month", y="Placements", markers=True,
                    color_discrete_sequence=[PRIMARY_COLOR],
                )
                fig.update_layout(margin=dict(t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)

        with c2:
            st.subheader("Placement Status Distribution")
            status_df = analytics.placement_status_distribution(df)
            if status_df.empty:
                _empty_chart_placeholder("No status data available.")
            else:
                fig = px.pie(
                    status_df, names="Status", values="Count", hole=0.45,
                    color_discrete_sequence=CHART_COLOR_SEQUENCE,
                )
                fig.update_layout(margin=dict(t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)


# ==========================================================================
# TRUST LAYER
# ==========================================================================
def render_trust_layer(df: pd.DataFrame) -> None:
    st.markdown("<div class='section-header'>🛡️ Trust Layer</div>", unsafe_allow_html=True)

    report = verification.compute_trust_score(df)

    c1, c2, c3, c4 = st.columns([0.22, 0.26, 0.26, 0.26])
    with c1:
        st.metric("Trust Score", f"{report['trust_score']}/100", report["grade"])
    with c2:
        st.metric("Missing Values", utils.fmt_int(report["missing"]["total_missing"]),
                   f"{report['missing']['pct_of_cells']}% of cells")
    with c3:
        st.metric("Duplicate Records", utils.fmt_int(report["duplicates"]["duplicate_rows"]),
                   f"{report['duplicates']['pct_of_rows']}% of rows")
    with c4:
        st.metric("Validation Issues", utils.fmt_int(report["validation"]["issues_found"]))

    with st.expander("View detailed data-quality breakdown"):
        st.write("**Missing values by column:**")
        if report["missing"]["by_column"]:
            st.table(pd.DataFrame(
                list(report["missing"]["by_column"].items()), columns=["Column", "Missing Count"]
            ))
        else:
            st.success("No missing values detected in the current selection.")

        st.write("**Validation rule checks:**")
        val = report["validation"]
        st.table(pd.DataFrame([
            {"Rule": "CGPA within 0–10 range", "Violations": val["invalid_cgpa"]},
            {"Rule": "Package within valid bounds", "Violations": val["invalid_package"]},
            {"Rule": "Placement Status is a recognized value", "Violations": val["invalid_status"]},
            {"Rule": "Offer Date not in the future", "Violations": val["invalid_dates"]},
            {"Rule": "Placed students have a recorded Company", "Violations": val["placed_missing_company"]},
        ]))


# ==========================================================================
# DRY RUN VERIFICATION
# ==========================================================================
def render_dry_run(df: pd.DataFrame) -> None:
    st.markdown("<div class='section-header'>✅ Dry Run Verification</div>", unsafe_allow_html=True)

    checklist = verification.dry_run_verification(df)

    for item in checklist:
        badge_class = {"PASS": "badge-pass", "WARN": "badge-warn", "FAIL": "badge-fail"}[item["status"]]
        st.markdown(
            f"<div style='display:flex; justify-content:space-between; align-items:center; "
            f"padding:10px 14px; background:white; border-radius:10px; margin-bottom:6px; "
            f"box-shadow:0 1px 4px rgba(0,0,0,0.05);'>"
            f"<div><strong>{item['stage']}</strong><br>"
            f"<span style='color:#5A6B7B; font-size:0.85rem;'>{item['detail']}</span></div>"
            f"<span class='{badge_class}'>{item['status']}</span>"
            f"</div>",
            unsafe_allow_html=True,
        )


# ==========================================================================
# REPORTING API EXPLORER
# ==========================================================================
def render_api_explorer(df: pd.DataFrame) -> None:
    st.markdown("<div class='section-header'>🔌 Reporting API Foundation (Mock Endpoints)</div>", unsafe_allow_html=True)
    st.caption("Simulated REST endpoints — no backend server required. Select an endpoint to preview its JSON response.")

    endpoint = st.selectbox(
        "Endpoint",
        [
            "GET /api/students",
            "GET /api/placements",
            "GET /api/statistics",
            "GET /api/companies",
            "GET /api/dashboard",
        ],
    )

    if endpoint == "GET /api/students":
        response = reporting_api.get_students(df, limit=10)
    elif endpoint == "GET /api/placements":
        response = reporting_api.get_placements(df, limit=10)
    elif endpoint == "GET /api/statistics":
        response = reporting_api.get_statistics(df)
    elif endpoint == "GET /api/companies":
        response = reporting_api.get_companies(df, top_n=10)
    else:
        response = reporting_api.get_dashboard(df)

    st.code(json.dumps(response, indent=2, default=str), language="json")


# ==========================================================================
# EXPORT CONTROLS
# ==========================================================================
def render_export_controls(df: pd.DataFrame) -> None:
    st.markdown("<div class='section-header'>⬇️ Export Data</div>", unsafe_allow_html=True)

    c1, c2, c3 = st.columns([0.25, 0.25, 0.5])
    with c1:
        st.download_button(
            "Download CSV",
            data=utils.to_csv_bytes(df),
            file_name="placemux_filtered_export.csv",
            mime="text/csv",
            use_container_width=True,
            disabled=df.empty,
        )
    with c2:
        st.download_button(
            "Download Excel",
            data=utils.to_excel_bytes(df, sheet_name="Filtered Placements"),
            file_name="placemux_filtered_export.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            disabled=df.empty,
        )
    with c3:
        if df.empty:
            st.caption("Export is disabled — no records match the current filters.")
        else:
            st.caption(f"Exports reflect the currently filtered view ({len(df):,} records).")


# ==========================================================================
# MAIN RENDER ENTRY POINT
# ==========================================================================
def render_dashboard() -> None:
    configure_page()
    render_header()

    raw_df = utils.load_dataset()

    if raw_df.empty:
        st.error(
            "⚠️ The dataset could not be loaded or is empty. "
            "Run `python data_generator.py` to generate `data/college_dataset.csv`, then reload."
        )

    filters = render_sidebar_filters(raw_df)
    filtered_df = utils.apply_filters(
        raw_df,
        colleges=filters["colleges"],
        departments=filters["departments"],
        grad_years=filters["grad_years"],
        statuses=filters["statuses"],
        companies=filters["companies"],
    )

    render_kpis(filtered_df)
    render_charts(filtered_df)

    st.markdown("---")
    left, right = st.columns(2)
    with left:
        render_trust_layer(filtered_df)
    with right:
        render_dry_run(filtered_df)

    st.markdown("---")
    render_api_explorer(filtered_df)

    st.markdown("---")
    render_export_controls(filtered_df)

    st.markdown("---")
    st.caption(
        "PlaceMux Phase 2 · Task 16 — College Portal & Reporting API Foundations. "
        "Built with Streamlit + Plotly. All data shown is synthetic and generated for demonstration purposes."
    )
