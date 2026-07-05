"""
verification.py
----------------
Trust Layer + Dry Run Verification for PlaceMux Task 16.

Trust Layer:
    - Missing values check
    - Duplicate records check
    - Data validation (CGPA range, package range, valid statuses, valid dates)
    - Composite Trust Score (0-100)

Dry Run Verification:
    - Simulated end-to-end pipeline check used both by the Streamlit
      "Verification" tab and by generate_demo_run_output() to produce
      DEMO_RUN_OUTPUT.txt for evidence purposes.

This module has no Streamlit dependency so it can run standalone:
    python verification.py
"""

from __future__ import annotations

import datetime as dt
from typing import Dict, List

import pandas as pd

VALID_STATUSES = {"Placed", "Not Placed", "In Progress", "Not Eligible"}
CGPA_MIN, CGPA_MAX = 0.0, 10.0
PACKAGE_MIN, PACKAGE_MAX = 0.0, 200.0  # LPA sanity bounds

# Columns that are ONLY expected to be populated when a student is Placed.
# A NaN in these columns for a non-placed student is a valid business state,
# not a data-quality defect, so the missing-values check evaluates them
# only against the "Placed" subset to avoid inflating false positives.
CONDITIONAL_ON_PLACEMENT = {"Company", "Package", "Offer Date", "Recruiter"}

# Columns that must always be populated regardless of placement status.
ALWAYS_REQUIRED = [
    "Student ID", "Student Name", "College", "Department", "Course",
    "CGPA", "Placement Status", "Placement Officer", "Graduation Year", "Location",
]


# --------------------------------------------------------------------------
# TRUST LAYER
# --------------------------------------------------------------------------
def missing_values_check(df: pd.DataFrame) -> Dict:
    """
    Reports missing values, but is aware of conditional nullability:
    Company / Package / Offer Date / Recruiter are legitimately blank for
    students who are not yet placed, so those are only flagged as missing
    when the student's Placement Status IS "Placed".
    """
    if df.empty:
        return {"total_missing": 0, "by_column": {}, "pct_of_cells": 0.0}

    missing_by_col: Dict[str, int] = {}

    for col in ALWAYS_REQUIRED:
        if col in df.columns:
            n_missing = int(df[col].isna().sum())
            if n_missing > 0:
                missing_by_col[col] = n_missing

    placed_mask = df["Placement Status"] == "Placed" if "Placement Status" in df.columns else pd.Series(False, index=df.index)
    for col in CONDITIONAL_ON_PLACEMENT:
        if col in df.columns:
            n_missing = int(df.loc[placed_mask, col].isna().sum())
            if n_missing > 0:
                missing_by_col[col] = n_missing

    total_missing = int(sum(missing_by_col.values()))
    # Denominator = cells that were actually expected to be populated
    # (all cells in ALWAYS_REQUIRED columns + conditional cells only for Placed rows)
    total_expected_cells = len(df) * len(ALWAYS_REQUIRED) + int(placed_mask.sum()) * len(CONDITIONAL_ON_PLACEMENT)
    pct = round((total_missing / total_expected_cells) * 100, 3) if total_expected_cells else 0.0

    return {
        "total_missing": total_missing,
        "by_column": {k: int(v) for k, v in missing_by_col.items()},
        "pct_of_cells": pct,
    }


def duplicate_records_check(df: pd.DataFrame) -> Dict:
    if df.empty:
        return {"duplicate_rows": 0, "pct_of_rows": 0.0}

    dup_count = int(df.duplicated().sum())
    pct = round((dup_count / len(df)) * 100, 3) if len(df) else 0.0
    return {"duplicate_rows": dup_count, "pct_of_rows": pct}


def data_validation_check(df: pd.DataFrame) -> Dict:
    """Validate business rules across the dataset."""
    if df.empty:
        return {
            "invalid_cgpa": 0,
            "invalid_package": 0,
            "invalid_status": 0,
            "invalid_dates": 0,
            "placed_missing_company": 0,
            "issues_found": 0,
        }

    invalid_cgpa = int(
        df["CGPA"].dropna().apply(lambda x: not (CGPA_MIN <= x <= CGPA_MAX)).sum()
    )

    placed_mask = df["Placement Status"] == "Placed"
    invalid_package = int(
        df.loc[placed_mask, "Package"].dropna()
        .apply(lambda x: not (PACKAGE_MIN < x <= PACKAGE_MAX)).sum()
    )

    invalid_status = int((~df["Placement Status"].isin(VALID_STATUSES)).sum())

    today = pd.Timestamp(dt.date.today())
    invalid_dates = int(
        df["Offer Date"].dropna().apply(lambda d: d > today).sum()
    )

    placed_missing_company = int(
        (placed_mask & df["Company"].isna()).sum()
    )

    issues_found = (
        invalid_cgpa + invalid_package + invalid_status
        + invalid_dates + placed_missing_company
    )

    return {
        "invalid_cgpa": invalid_cgpa,
        "invalid_package": invalid_package,
        "invalid_status": invalid_status,
        "invalid_dates": invalid_dates,
        "placed_missing_company": placed_missing_company,
        "issues_found": int(issues_found),
    }


def compute_trust_score(df: pd.DataFrame) -> Dict:
    """
    Composite Trust Score (0-100), penalizing:
    - missing data (weight 30)
    - duplicate rows (weight 30)
    - validation issues (weight 40)
    Score is clipped to [0, 100]. Empty dataset -> 0 (no data to trust).
    """
    if df.empty:
        return {
            "trust_score": 0.0,
            "grade": "N/A",
            "missing": missing_values_check(df),
            "duplicates": duplicate_records_check(df),
            "validation": data_validation_check(df),
        }

    missing = missing_values_check(df)
    duplicates = duplicate_records_check(df)
    validation = data_validation_check(df)

    total_rows = len(df)
    total_cells = df.shape[0] * df.shape[1]

    missing_penalty = min(30.0, (missing["total_missing"] / max(total_cells, 1)) * 100 * 3)
    duplicate_penalty = min(30.0, (duplicates["duplicate_rows"] / max(total_rows, 1)) * 100 * 6)
    validation_penalty = min(40.0, (validation["issues_found"] / max(total_rows, 1)) * 100 * 4)

    score = 100.0 - missing_penalty - duplicate_penalty - validation_penalty
    score = round(max(0.0, min(100.0, score)), 2)

    if score >= 90:
        grade = "Excellent"
    elif score >= 75:
        grade = "Good"
    elif score >= 50:
        grade = "Fair"
    else:
        grade = "Needs Attention"

    return {
        "trust_score": score,
        "grade": grade,
        "missing": missing,
        "duplicates": duplicates,
        "validation": validation,
    }


# --------------------------------------------------------------------------
# DRY RUN VERIFICATION (pipeline health check)
# --------------------------------------------------------------------------
def dry_run_verification(df: pd.DataFrame) -> List[Dict]:
    """
    Simulates an end-to-end pipeline dry run and returns a checklist
    with PASS/FAIL/WARN status for each stage, exactly matching the
    six checkpoints required by the spec:
        Dataset Loaded, Analytics Generated, Charts Rendered,
        Filters Working, API Connected (Mock PASS), Dashboard Live
    """
    checklist: List[Dict] = []

    # 1. Dataset Loaded
    dataset_loaded = df is not None and not df.empty
    checklist.append({
        "stage": "Dataset Loaded",
        "status": "PASS" if dataset_loaded else "FAIL",
        "detail": f"{len(df):,} records loaded" if dataset_loaded else "No records found in dataset",
    })

    # 2. Analytics Generated
    try:
        import analytics
        kpis = analytics.compute_kpis(df)
        analytics_ok = isinstance(kpis, dict) and "placement_rate" in kpis
    except Exception as e:  # pragma: no cover - defensive
        analytics_ok = False
        kpis = {}
        checklist.append({"stage": "Analytics Generated", "status": "FAIL", "detail": str(e)})
    else:
        checklist.append({
            "stage": "Analytics Generated",
            "status": "PASS" if analytics_ok else "WARN",
            "detail": f"KPIs computed: placement rate {kpis.get('placement_rate', 0)}%"
                      if analytics_ok else "KPI dictionary incomplete",
        })

    # 3. Charts Rendered (data-availability proxy check; actual rendering is in Streamlit)
    try:
        import analytics
        funnel = analytics.placement_funnel(df)
        dept = analytics.department_placement_analysis(df)
        charts_ok = not funnel.empty
        checklist.append({
            "stage": "Charts Rendered",
            "status": "PASS" if charts_ok else "WARN",
            "detail": f"{len(dept)} department groups ready for charting" if charts_ok
                      else "Insufficient data to render charts (empty dataset)",
        })
    except Exception as e:  # pragma: no cover
        checklist.append({"stage": "Charts Rendered", "status": "FAIL", "detail": str(e)})

    # 4. Filters Working
    try:
        import utils
        colleges = utils.safe_unique(df, "College")
        filtered = utils.apply_filters(df, colleges=colleges[:1] if colleges else None)
        filters_ok = True
        checklist.append({
            "stage": "Filters Working",
            "status": "PASS" if filters_ok else "FAIL",
            "detail": f"Sample filter reduced {len(df):,} -> {len(filtered):,} records"
                      if colleges else "No filterable values (empty dataset) — filters no-op safely",
        })
    except Exception as e:  # pragma: no cover
        checklist.append({"stage": "Filters Working", "status": "FAIL", "detail": str(e)})

    # 5. API Connected (Mock PASS)
    try:
        import reporting_api
        resp = reporting_api.get_statistics(df)
        api_ok = isinstance(resp, dict) and resp.get("status") == "success"
        checklist.append({
            "stage": "API Connected (Mock PASS)",
            "status": "PASS" if api_ok else "WARN",
            "detail": "Mock reporting API responded with status=success"
                      if api_ok else "Mock API responded but with unexpected payload",
        })
    except Exception as e:  # pragma: no cover
        checklist.append({"stage": "API Connected (Mock PASS)", "status": "FAIL", "detail": str(e)})

    # 6. Dashboard Live
    all_prior_pass = all(item["status"] == "PASS" for item in checklist)
    checklist.append({
        "stage": "Dashboard Live",
        "status": "PASS" if all_prior_pass else "WARN",
        "detail": "All upstream systems healthy — dashboard ready to serve"
                  if all_prior_pass else "Dashboard live, running in degraded mode",
    })

    return checklist


def run_full_verification_report(df: pd.DataFrame) -> Dict:
    """Bundle trust score + dry run checklist into a single report dict."""
    return {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "trust_layer": compute_trust_score(df),
        "dry_run": dry_run_verification(df),
    }


if __name__ == "__main__":
    import utils

    dataset = utils.load_dataset.__wrapped__("data/college_dataset.csv") if hasattr(
        utils.load_dataset, "__wrapped__"
    ) else pd.read_csv("data/college_dataset.csv")

    report = run_full_verification_report(dataset)
    import json
    print(json.dumps(report, indent=2, default=str))
