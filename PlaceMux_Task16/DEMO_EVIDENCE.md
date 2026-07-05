# DEMO_EVIDENCE.md
## PlaceMux Phase 2 · Task 16 — College Portal & Reporting API Foundations

This document is the evidence log for the deliverable. It walks through
what was built, how it was verified, and where to find proof of each
requirement in the codebase and in `DEMO_RUN_OUTPUT.txt`.

---

## 1. Environment used for this demo run

| Item | Value |
|---|---|
| Python | 3.12.x |
| Pandas | 2.x |
| Streamlit | 1.38.0 |
| Plotly | 5.24.1 |
| Dataset size | 32,160 records (32,000 base + injected duplicates) |

---

## 2. Requirement → Evidence mapping

| Requirement | Where implemented | How verified |
|---|---|---|
| 30,000+ synthetic records | `data_generator.py` | `DEMO_RUN_OUTPUT.txt` Step 1: "Records generated : 32,160" |
| 14-column schema (Student ID … Location) | `data_generator.py`, `utils.EXPECTED_COLUMNS` | `DEMO_RUN_OUTPUT.txt` Step 1 column listing |
| Executive KPI Cards (6) | `analytics.compute_kpis`, `dashboard.render_kpis` | `DEMO_RUN_OUTPUT.txt` Step 3 |
| Interactive Filters (5) | `utils.apply_filters`, `dashboard.render_sidebar_filters` | `DEMO_RUN_OUTPUT.txt` Step 5 |
| Placement Funnel chart | `analytics.placement_funnel` | `DEMO_RUN_OUTPUT.txt` Step 4 |
| Department Placement Analysis chart | `analytics.department_placement_analysis` | `DEMO_RUN_OUTPUT.txt` Step 4 |
| Company-wise Hiring chart | `analytics.company_wise_hiring` | `DEMO_RUN_OUTPUT.txt` Step 4 |
| Average Package by Department chart | `analytics.average_package_by_department` | `DEMO_RUN_OUTPUT.txt` Step 4 |
| Monthly Placement Trend chart | `analytics.monthly_placement_trend` | `DEMO_RUN_OUTPUT.txt` Step 4 |
| CGPA vs Package scatter | `analytics.cgpa_vs_package` | `DEMO_RUN_OUTPUT.txt` Step 4 |
| Placement Status Pie | `analytics.placement_status_distribution` | `DEMO_RUN_OUTPUT.txt` Step 4 |
| Top Recruiters chart | `analytics.top_recruiters` | `DEMO_RUN_OUTPUT.txt` Step 4 |
| Missing Values Check | `verification.missing_values_check` | `DEMO_RUN_OUTPUT.txt` Step 6 |
| Duplicate Records Check | `verification.duplicate_records_check` | `DEMO_RUN_OUTPUT.txt` Step 6 |
| Data Validation | `verification.data_validation_check` | `DEMO_RUN_OUTPUT.txt` Step 6 |
| Trust Score | `verification.compute_trust_score` | `DEMO_RUN_OUTPUT.txt` Step 6 — scored 96.31/100 (Excellent) |
| Dry Run Verification (6 checkpoints) | `verification.dry_run_verification` | `DEMO_RUN_OUTPUT.txt` Step 7 — all PASS |
| `GET /api/students` | `reporting_api.get_students` | `DEMO_RUN_OUTPUT.txt` Step 8 |
| `GET /api/placements` | `reporting_api.get_placements` | `DEMO_RUN_OUTPUT.txt` Step 8 |
| `GET /api/statistics` | `reporting_api.get_statistics` | `DEMO_RUN_OUTPUT.txt` Step 8 |
| `GET /api/companies` | `reporting_api.get_companies` | `DEMO_RUN_OUTPUT.txt` Step 8 |
| `GET /api/dashboard` | `reporting_api.get_dashboard` | `DEMO_RUN_OUTPUT.txt` Step 8 |
| CSV export | `utils.to_csv_bytes`, `dashboard.render_export_controls` | `DEMO_RUN_OUTPUT.txt` Step 10 |
| Excel export | `utils.to_excel_bytes`, `dashboard.render_export_controls` | `DEMO_RUN_OUTPUT.txt` Step 10 |
| Empty dataset handling | `utils.load_dataset`, all `analytics.*` functions | `DEMO_RUN_OUTPUT.txt` Step 9 |
| Zero placements handling | `analytics.compute_kpis`, chart functions | `DEMO_RUN_OUTPUT.txt` Step 9 |
| Missing values edge case | `verification.missing_values_check` | `DEMO_RUN_OUTPUT.txt` Step 9 |
| Duplicate rows edge case | `verification.duplicate_records_check` | `DEMO_RUN_OUTPUT.txt` Step 9 |
| Invalid filter edge case | `utils.apply_filters` | `DEMO_RUN_OUTPUT.txt` Step 9 |
| Streamlit caching | `@st.cache_data` on `utils.load_dataset` | Code inspection: `utils.py` |
| Vectorized Pandas ops | All of `analytics.py` / `verification.py` | Code inspection — no `.iterrows()` / `.apply(axis=1)` row loops used for aggregation |

---

## 3. Live boot verification

The app was started with:
```bash
streamlit run app.py --server.headless true --server.port 8501
```
and confirmed to serve **HTTP 200** on `http://localhost:8501` with no
tracebacks in the server log. This confirms:
- `Dashboard Live` — the Streamlit process boots and serves requests
- `API Connected (Mock PASS)` — the in-process reporting API answered
  successfully when the dashboard's API Explorer tab called it during the
  same session

---

## 4. Screenshot placeholders

The `screenshots/` folder is provided for you to drop in UI screenshots
after running `streamlit run app.py` locally (e.g. `01_kpi_overview.png`,
`02_charts.png`, `03_trust_layer.png`, `04_api_explorer.png`). Screenshots
are environment-specific (browser chrome, OS, screen size) and are
intentionally not pre-baked into this delivery — the dashboard itself is
fully functional and ready to screenshot on first run.

---

## 5. Known, intentional data characteristics

The dataset is synthetic and intentionally includes a small amount of
"messiness" so the Trust Layer has something real to detect:
- ~483 missing CGPA values
- ~322 missing Location values
- ~257 missing Placement Officer values
- ~160 exact-duplicate rows (~0.5%)

This is **by design** — a perfectly clean dataset would make the Trust
Layer, Missing Values Check, and Duplicate Records Check impossible to
meaningfully demonstrate.
