# 🎓 PlaceMux — College Portal & Reporting API Foundations
### Phase 2 · Task 16 — College Placement Dashboard

PlaceMux is a modular, production-style Streamlit application that lets a
college placement cell monitor placement performance end-to-end: executive
KPIs, department/company analytics, data-quality trust scoring, a dry-run
health check, and a simulated Reporting API — all backed by a 32,000+ row
synthetic placement dataset.

---

## 1. Features

### 📊 Executive KPI Cards
- Total Students, Eligible Students, Placed Students
- Placement Rate, Average Package, Highest Package
- All KPIs degrade gracefully to safe zero-states on empty/filtered data

### 🔎 Interactive Filters (sidebar)
- College, Department, Graduation Year, Placement Status, Company
- Multi-select, composable, and safe against invalid/nonexistent values

### 📈 Chart Suite (Plotly, 8 visualizations)
| Chart | Insight |
|---|---|
| Placement Funnel | Total → Eligible → Placed drop-off |
| Department Placement Analysis | Placement rate per department |
| Company-wise Hiring | Top recruiting companies by volume |
| Average Package by Department | Compensation benchmarking |
| Monthly Placement Trend | Seasonality of offers over time |
| CGPA vs Package Scatter | Academic performance vs. compensation |
| Placement Status Pie | Placed / Not Placed / In Progress / Not Eligible |
| Top Recruiters | Most active recruiter contacts |

### 🛡️ Trust Layer
- **Missing Values Check** — column-level, aware of conditional nullability
  (e.g. `Company`/`Package` are legitimately blank for non-placed students)
- **Duplicate Records Check** — exact-row duplication detection
- **Data Validation** — CGPA bounds, package sanity bounds, valid status
  enum, no future-dated offers, placed students must have a company
- **Composite Trust Score (0–100)** with a letter grade (Excellent / Good /
  Fair / Needs Attention)

### ✅ Dry Run Verification
Six-stage pipeline health check, each reporting PASS / WARN / FAIL:
`Dataset Loaded → Analytics Generated → Charts Rendered → Filters Working →
API Connected (Mock PASS) → Dashboard Live`

### 🔌 Reporting API Foundation (mock, no backend framework)
`reporting_api.py` simulates five REST endpoints, each returning a clean
JSON envelope (`status`, `endpoint`, `generated_at`, `count`, `data`):
- `GET /api/students`
- `GET /api/placements`
- `GET /api/statistics`
- `GET /api/companies`
- `GET /api/dashboard`

An in-dashboard **API Explorer** tab lets you pick an endpoint and preview
its live JSON response against the currently filtered dataset.

### ⬇️ Export
- CSV download of the current filtered view
- Excel (`.xlsx`) download of the current filtered view
- Both disabled safely when the filtered view is empty

---

## 2. Architecture

```
                     ┌─────────────────┐
                     │   app.py         │  Streamlit entry point
                     └────────┬─────────┘
                              │
                     ┌────────▼─────────┐
                     │  dashboard.py     │  UI: filters, KPIs, charts,
                     │                   │  Trust Layer, Dry Run, API
                     │                   │  Explorer, Export
                     └───┬───────┬───┬───┘
              ┌──────────┘       │   └───────────┐
   ┌──────────▼─────┐  ┌─────────▼───────┐  ┌────▼───────────────┐
   │  utils.py       │  │  analytics.py   │  │  reporting_api.py   │
   │  data loading,  │  │  KPI & chart    │  │  mock JSON REST     │
   │  filtering,     │  │  aggregations   │  │  endpoints          │
   │  formatting,    │  │  (vectorized)   │  │                     │
   │  export         │  └─────────────────┘  └─────────────────────┘
   └────────┬────────┘
            │
   ┌────────▼────────┐        ┌──────────────────┐
   │ data_generator.py│───────▶│ data/college_    │
   │ synthetic dataset│        │ dataset.csv      │
   └──────────────────┘        └──────────────────┘

   ┌──────────────────┐
   │  verification.py  │  Trust Layer + Dry Run Verification
   │  (used by both    │  (standalone-runnable)
   │  dashboard & CLI) │
   └───────────────────┘
```

**Design principles**
- **Separation of concerns**: UI (`dashboard.py`) never computes analytics
  directly — it always calls into `analytics.py` / `verification.py` /
  `reporting_api.py`.
- **No Streamlit dependency outside dashboard.py / utils.py's caching** —
  `analytics.py`, `verification.py`, and `reporting_api.py` are pure Python
  + Pandas, so they can be unit-tested or reused in a future FastAPI/Flask
  backend without modification.
- **Defensive by default** — every aggregation function checks for an empty
  input and returns a correctly-shaped empty result instead of raising.

---

## 3. Folder Structure

```
PlaceMux_Task16/
│
├── app.py                  # Streamlit entry point (thin wrapper)
├── dashboard.py             # Main UI: KPIs, filters, charts, panels
├── analytics.py             # Vectorized KPI & chart aggregations
├── reporting_api.py         # Mock REST API (/api/students, etc.)
├── data_generator.py        # Synthetic dataset generator (32,000+ rows)
├── utils.py                 # Caching, filtering, formatting, export
├── verification.py          # Trust Layer + Dry Run Verification
├── requirements.txt
├── README.md
├── DEMO_EVIDENCE.md          # Narrative walkthrough of what was tested
├── DEMO_RUN_OUTPUT.txt       # Captured console output of a full dry run
│
├── data/
│   └── college_dataset.csv   # 32,000+ synthetic placement records
│
├── screenshots/               # Place UI screenshots here for evidence
│   └── .gitkeep
│
└── assets/                    # Static assets (logos, icons, etc.)
    └── .gitkeep
```

---

## 4. Installation

**Requirements:** Python 3.10+

```bash
# 1. Clone / unzip the project, then move into it
cd PlaceMux_Task16

# 2. (Recommended) create a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Generate the synthetic dataset (already included, but regenerate any time)
python data_generator.py

# 5. Run the dashboard
streamlit run app.py
```

The app opens at `http://localhost:8501` by default.

### Regenerating demo evidence
```bash
# Re-run the full pipeline and capture fresh console evidence
python -c "import verification, pandas as pd; df = pd.read_csv('data/college_dataset.csv'); print(verification.run_full_verification_report.__doc__)"
```
(See `DEMO_RUN_OUTPUT.txt` for a full captured run.)

---

## 5. Dataset Schema

| Column | Type | Notes |
|---|---|---|
| Student ID | string | Unique identifier, e.g. `STU100042` |
| Student Name | string | Synthetic full name |
| College | string | One of 20 realistic Indian colleges/universities |
| Department | string | One of 10 engineering/tech departments |
| Course | string | Degree program tied to Department |
| CGPA | float | 4.0 – 10.0, normally distributed around 7.4 |
| Placement Status | enum | `Placed`, `Not Placed`, `In Progress`, `Not Eligible` |
| Company | string | Populated only when Placed |
| Package | float (LPA) | Populated only when Placed, CGPA-correlated |
| Offer Date | date | Populated only when Placed, within placement season |
| Recruiter | string | Populated only when Placed |
| Placement Officer | string | College placement officer of record |
| Graduation Year | int | 2021 – 2026 |
| Location | string | Job/campus location |

The generator deliberately injects a small amount of missing data (~1.5%
CGPA, ~1% Location, ~0.8% Placement Officer) and ~0.5% duplicate rows so the
Trust Layer has real, non-trivial issues to surface — this is intentional
and demonstrates the data-quality tooling working as designed, not a bug.

---

## 6. Testing & Verification

This project ships with three layers of evidence:

1. **`verification.py`** can be run standalone (`python verification.py`) to
   print a full JSON Trust Score + Dry Run report against the current
   dataset.
2. **`reporting_api.py`** can be run standalone (`python reporting_api.py`)
   to smoke-test all mock endpoints from the command line.
3. **`DEMO_RUN_OUTPUT.txt`** contains a captured, end-to-end run covering
   data generation, loading, KPIs, every chart aggregation, filters
   (valid + invalid), the Trust Layer, the Dry Run checklist, all five API
   endpoints, and five explicit edge cases.

### Edge cases explicitly covered
| Case | Handling |
|---|---|
| Empty dataset | KPIs return zero-state dict; Trust Score = 0; Dry Run reports `Dataset Loaded: FAIL` without crashing |
| Zero placements | Placement-dependent charts render an informational empty-state message instead of erroring |
| Missing values | Detected and quantified per-column by the Trust Layer; conditional nullability is respected |
| Duplicate rows | Detected via `DataFrame.duplicated()`; contributes to Trust Score penalty |
| Invalid filter values | `apply_filters()` simply returns zero matching rows — no exceptions |

---

## 7. Performance

- **`@st.cache_data`** wraps dataset loading — the 32k-row CSV is parsed
  once per session, not on every filter interaction.
- **All aggregations are vectorized** Pandas (`groupby`, `value_counts`,
  boolean masks) — no Python-level row iteration anywhere in
  `analytics.py` or `verification.py`.
- Chart rendering is scoped to already-filtered, already-aggregated small
  DataFrames (tens of rows), keeping Plotly render times fast even though
  the source dataset has 32,000+ rows.

---

## 8. Future Improvements

- Replace `reporting_api.py`'s in-process mock with a real FastAPI service
  and point the dashboard at it over HTTP (the JSON contracts are already
  designed to be a drop-in match).
- Add authentication/role-based access (Placement Officer vs. Management
  vs. Student views).
- Persist Trust Score history over time to track data-quality trends.
- Add PDF report generation for board-level placement summaries.
- Add year-over-year comparison views and predictive placement-rate
  forecasting.

---

## 9. Tech Stack

| Layer | Technology |
|---|---|
| UI | Streamlit |
| Charts | Plotly Express |
| Data | Pandas, NumPy |
| Export | XlsxWriter, openpyxl |

---

## 10. License & Disclaimer

All data in `data/college_dataset.csv` is **synthetically generated** for
demonstration purposes only. No real student, company, or recruiter
information is used anywhere in this project.
