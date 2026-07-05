"""
reporting_api.py
----------------
Reporting API Foundation for PlaceMux Task 16.

This module simulates REST API endpoints WITHOUT a backend framework
(no Flask/FastAPI needed). Each function below represents an endpoint and
returns a plain JSON-serializable Python dict, exactly as a real REST
endpoint would return in its response body. This keeps the project
dependency-light while still demonstrating a clean API contract that could
be lifted directly into FastAPI/Flask/Django in a future phase.

Simulated endpoints:
    GET /api/students      -> get_students(df, limit)
    GET /api/placements    -> get_placements(df, limit)
    GET /api/statistics    -> get_statistics(df)
    GET /api/companies     -> get_companies(df)
    GET /api/dashboard     -> get_dashboard(df)

Every endpoint follows a consistent envelope:
    {
        "status": "success" | "error",
        "endpoint": "<path>",
        "generated_at": "<iso timestamp>",
        "count": <int, optional>,
        "data": <payload>
    }
"""

from __future__ import annotations

import datetime as dt
import json
from typing import Any, Dict

import pandas as pd

import analytics


def _now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def _envelope(endpoint: str, data: Any, count: int = None, status: str = "success") -> Dict:
    payload = {
        "status": status,
        "endpoint": endpoint,
        "generated_at": _now(),
        "data": data,
    }
    if count is not None:
        payload["count"] = count
    return payload


def _df_to_records(df: pd.DataFrame) -> list:
    """Safely convert a DataFrame to JSON-friendly records (handles NaT/NaN)."""
    if df is None or df.empty:
        return []
    clean = df.copy()
    for col in clean.columns:
        if pd.api.types.is_datetime64_any_dtype(clean[col]):
            clean[col] = clean[col].dt.strftime("%Y-%m-%d")
    clean = clean.where(pd.notnull(clean), None)
    return clean.to_dict(orient="records")


# --------------------------------------------------------------------------
# GET /api/students
# --------------------------------------------------------------------------
def get_students(df: pd.DataFrame, limit: int = 100) -> Dict:
    """Return a page of student records."""
    if df is None or df.empty:
        return _envelope("/api/students", [], count=0)

    cols = ["Student ID", "Student Name", "College", "Department", "Course",
            "CGPA", "Graduation Year", "Location"]
    subset = df[cols].head(max(limit, 0))
    return _envelope("/api/students", _df_to_records(subset), count=len(subset))


# --------------------------------------------------------------------------
# GET /api/placements
# --------------------------------------------------------------------------
def get_placements(df: pd.DataFrame, limit: int = 100) -> Dict:
    """Return a page of placement records (placed students only)."""
    if df is None or df.empty:
        return _envelope("/api/placements", [], count=0)

    placed = df[df["Placement Status"] == "Placed"]
    cols = ["Student ID", "Student Name", "College", "Department", "Company",
            "Package", "Offer Date", "Recruiter", "Placement Officer"]
    subset = placed[cols].head(max(limit, 0))
    return _envelope("/api/placements", _df_to_records(subset), count=len(subset))


# --------------------------------------------------------------------------
# GET /api/statistics
# --------------------------------------------------------------------------
def get_statistics(df: pd.DataFrame) -> Dict:
    """Return aggregate KPI statistics for the (optionally filtered) dataset."""
    kpis = analytics.compute_kpis(df)
    return _envelope("/api/statistics", kpis)


# --------------------------------------------------------------------------
# GET /api/companies
# --------------------------------------------------------------------------
def get_companies(df: pd.DataFrame, top_n: int = 20) -> Dict:
    """Return company-wise hiring statistics."""
    hiring = analytics.company_wise_hiring(df, top_n=top_n)
    return _envelope("/api/companies", _df_to_records(hiring), count=len(hiring))


# --------------------------------------------------------------------------
# GET /api/dashboard
# --------------------------------------------------------------------------
def get_dashboard(df: pd.DataFrame) -> Dict:
    """
    Composite endpoint returning everything a dashboard front-end would need
    in a single round trip: KPIs, funnel, department analysis, and top companies.
    """
    payload = {
        "kpis": analytics.compute_kpis(df),
        "funnel": _df_to_records(analytics.placement_funnel(df)),
        "department_analysis": _df_to_records(analytics.department_placement_analysis(df)),
        "top_companies": _df_to_records(analytics.company_wise_hiring(df, top_n=10)),
        "status_distribution": _df_to_records(analytics.placement_status_distribution(df)),
    }
    return _envelope("/api/dashboard", payload)


# --------------------------------------------------------------------------
# Simple CLI harness — lets reporting_api.py be run standalone for a smoke test
# --------------------------------------------------------------------------
if __name__ == "__main__":
    import utils

    dataset = pd.read_csv("data/college_dataset.csv") if __name__ == "__main__" else None
    try:
        dataset = utils.load_dataset("data/college_dataset.csv")
    except Exception:
        dataset = pd.read_csv("data/college_dataset.csv")

    print("=== /api/statistics ===")
    print(json.dumps(get_statistics(dataset), indent=2, default=str))

    print("\n=== /api/companies (top 5) ===")
    print(json.dumps(get_companies(dataset, top_n=5), indent=2, default=str))

    print("\n=== /api/students (first 2) ===")
    print(json.dumps(get_students(dataset, limit=2), indent=2, default=str))
