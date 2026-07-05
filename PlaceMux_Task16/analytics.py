"""
analytics.py
------------
Pure analytics layer for the PlaceMux College Dashboard.

Every function here:
- takes a (possibly filtered) DataFrame,
- uses vectorized Pandas operations (no python-level row loops),
- degrades gracefully to safe/empty results when the input is empty
  or a placement rate cannot be computed (zero students, zero placements).

This module has no Streamlit dependency, so it can be unit-tested or
reused by reporting_api.py independently of the UI layer.
"""

from __future__ import annotations

from typing import Dict

import numpy as np
import pandas as pd

PLACED_LABEL = "Placed"
NOT_ELIGIBLE_LABEL = "Not Eligible"


# --------------------------------------------------------------------------
# KPI CARDS
# --------------------------------------------------------------------------
def compute_kpis(df: pd.DataFrame) -> Dict[str, float]:
    """
    Compute executive KPI card values.
    Returns zeros/safe defaults for an empty dataset (no ZeroDivisionError).
    """
    total_students = len(df)

    if total_students == 0:
        return {
            "total_students": 0,
            "eligible_students": 0,
            "placed_students": 0,
            "placement_rate": 0.0,
            "average_package": 0.0,
            "highest_package": 0.0,
        }

    eligible_students = int((df["Placement Status"] != NOT_ELIGIBLE_LABEL).sum())
    placed_students = int((df["Placement Status"] == PLACED_LABEL).sum())

    placement_rate = (
        (placed_students / eligible_students * 100.0) if eligible_students > 0 else 0.0
    )

    placed_packages = df.loc[df["Placement Status"] == PLACED_LABEL, "Package"].dropna()
    average_package = float(placed_packages.mean()) if not placed_packages.empty else 0.0
    highest_package = float(placed_packages.max()) if not placed_packages.empty else 0.0

    return {
        "total_students": total_students,
        "eligible_students": eligible_students,
        "placed_students": placed_students,
        "placement_rate": round(placement_rate, 2),
        "average_package": round(average_package, 2),
        "highest_package": round(highest_package, 2),
    }


# --------------------------------------------------------------------------
# CHART-READY AGGREGATIONS
# --------------------------------------------------------------------------
def placement_funnel(df: pd.DataFrame) -> pd.DataFrame:
    """Stages: Total Students -> Eligible -> Placed."""
    if df.empty:
        return pd.DataFrame({"Stage": ["Total Students", "Eligible", "Placed"], "Count": [0, 0, 0]})

    total = len(df)
    eligible = int((df["Placement Status"] != NOT_ELIGIBLE_LABEL).sum())
    placed = int((df["Placement Status"] == PLACED_LABEL).sum())

    return pd.DataFrame({
        "Stage": ["Total Students", "Eligible", "Placed"],
        "Count": [total, eligible, placed],
    })


def department_placement_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Placed count & placement rate per department."""
    if df.empty:
        return pd.DataFrame(columns=["Department", "Total", "Placed", "Placement Rate"])

    grouped = df.groupby("Department", dropna=False).agg(
        Total=("Student ID", "count"),
        Placed=("Placement Status", lambda s: (s == PLACED_LABEL).sum()),
    ).reset_index()

    grouped["Placement Rate"] = np.where(
        grouped["Total"] > 0, (grouped["Placed"] / grouped["Total"] * 100).round(2), 0.0
    )
    return grouped.sort_values("Placement Rate", ascending=False)


def company_wise_hiring(df: pd.DataFrame, top_n: int = 15) -> pd.DataFrame:
    """Top N companies by number of students hired."""
    placed = df[df["Placement Status"] == PLACED_LABEL]
    if placed.empty:
        return pd.DataFrame(columns=["Company", "Hires"])

    counts = placed["Company"].value_counts().head(top_n).reset_index()
    counts.columns = ["Company", "Hires"]
    return counts


def average_package_by_department(df: pd.DataFrame) -> pd.DataFrame:
    placed = df[(df["Placement Status"] == PLACED_LABEL) & df["Package"].notna()]
    if placed.empty:
        return pd.DataFrame(columns=["Department", "Average Package"])

    grouped = placed.groupby("Department", dropna=False)["Package"].mean().round(2).reset_index()
    grouped.columns = ["Department", "Average Package"]
    return grouped.sort_values("Average Package", ascending=False)


def monthly_placement_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Placements grouped by offer month (YYYY-MM)."""
    placed = df[(df["Placement Status"] == PLACED_LABEL) & df["Offer Date"].notna()].copy()
    if placed.empty:
        return pd.DataFrame(columns=["Month", "Placements"])

    placed["Month"] = pd.to_datetime(placed["Offer Date"]).dt.to_period("M").astype(str)
    grouped = placed.groupby("Month").size().reset_index(name="Placements")
    return grouped.sort_values("Month")


def cgpa_vs_package(df: pd.DataFrame) -> pd.DataFrame:
    placed = df[(df["Placement Status"] == PLACED_LABEL) & df["Package"].notna() & df["CGPA"].notna()]
    return placed[["CGPA", "Package", "Department", "Company", "Student Name"]].copy()


def placement_status_distribution(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["Status", "Count"])
    counts = df["Placement Status"].value_counts().reset_index()
    counts.columns = ["Status", "Count"]
    return counts


def top_recruiters(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    placed = df[df["Placement Status"] == PLACED_LABEL]
    if placed.empty:
        return pd.DataFrame(columns=["Recruiter", "Placements Facilitated"])
    counts = placed["Recruiter"].value_counts().head(top_n).reset_index()
    counts.columns = ["Recruiter", "Placements Facilitated"]
    return counts


def college_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Per-college placement summary — useful for multi-college portals."""
    if df.empty:
        return pd.DataFrame(columns=["College", "Total", "Placed", "Placement Rate", "Average Package"])

    grouped = df.groupby("College", dropna=False).agg(
        Total=("Student ID", "count"),
        Placed=("Placement Status", lambda s: (s == PLACED_LABEL).sum()),
    ).reset_index()

    avg_pkg = (
        df[df["Placement Status"] == PLACED_LABEL]
        .groupby("College", dropna=False)["Package"].mean()
        .round(2)
    )
    grouped["Average Package"] = grouped["College"].map(avg_pkg).fillna(0.0)
    grouped["Placement Rate"] = np.where(
        grouped["Total"] > 0, (grouped["Placed"] / grouped["Total"] * 100).round(2), 0.0
    )
    return grouped.sort_values("Placement Rate", ascending=False)
