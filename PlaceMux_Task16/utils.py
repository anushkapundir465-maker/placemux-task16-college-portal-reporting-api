"""
utils.py
--------
Shared helper utilities used across the PlaceMux dashboard:
- Cached data loading
- Safe/defensive filtering helpers
- Export helpers (CSV / Excel)
- Formatting helpers (currency, percentages)

Keeping these in one module avoids duplicated logic between
dashboard.py, analytics.py and reporting_api.py.
"""

from __future__ import annotations

import io
import os
from typing import Iterable, Optional

import pandas as pd
import streamlit as st

DATA_PATH_DEFAULT = os.path.join("data", "college_dataset.csv")

EXPECTED_COLUMNS = [
    "Student ID", "Student Name", "College", "Department", "Course",
    "CGPA", "Placement Status", "Company", "Package", "Offer Date",
    "Recruiter", "Placement Officer", "Graduation Year", "Location",
]


# --------------------------------------------------------------------------
# Data loading (cached)
# --------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_dataset(path: str = DATA_PATH_DEFAULT) -> pd.DataFrame:
    """
    Load the placement dataset from disk with defensive handling for:
    - missing file
    - empty file
    - malformed columns

    Returns an empty (but correctly-columned) DataFrame if anything goes wrong,
    so downstream code never has to special-case a crash.
    """
    if not os.path.exists(path):
        return pd.DataFrame(columns=EXPECTED_COLUMNS)

    try:
        df = pd.read_csv(path)
    except (pd.errors.EmptyDataError, pd.errors.ParserError):
        return pd.DataFrame(columns=EXPECTED_COLUMNS)

    if df.empty:
        return pd.DataFrame(columns=EXPECTED_COLUMNS)

    # Ensure all expected columns exist, even if the CSV is partially malformed
    for col in EXPECTED_COLUMNS:
        if col not in df.columns:
            df[col] = pd.NA

    df = df[EXPECTED_COLUMNS]

    # Type coercion (defensive - handles hand-edited / corrupted CSVs)
    df["CGPA"] = pd.to_numeric(df["CGPA"], errors="coerce")
    df["Package"] = pd.to_numeric(df["Package"], errors="coerce")
    df["Graduation Year"] = pd.to_numeric(df["Graduation Year"], errors="coerce").astype("Int64")
    df["Offer Date"] = pd.to_datetime(df["Offer Date"], errors="coerce")

    return df


def reload_dataset(path: str = DATA_PATH_DEFAULT) -> pd.DataFrame:
    """Clear cache and reload — used by the 'Refresh Data' control."""
    load_dataset.clear()
    return load_dataset(path)


# --------------------------------------------------------------------------
# Filtering
# --------------------------------------------------------------------------
def safe_unique(df: pd.DataFrame, column: str) -> list:
    """Return sorted unique non-null values for a column, or [] if absent/empty."""
    if df is None or df.empty or column not in df.columns:
        return []
    values = df[column].dropna().unique().tolist()
    try:
        return sorted(values)
    except TypeError:
        return sorted(values, key=str)


def apply_filters(
    df: pd.DataFrame,
    colleges: Optional[Iterable[str]] = None,
    departments: Optional[Iterable[str]] = None,
    grad_years: Optional[Iterable[int]] = None,
    statuses: Optional[Iterable[str]] = None,
    companies: Optional[Iterable[str]] = None,
) -> pd.DataFrame:
    """
    Apply interactive filters defensively.
    - Empty / None selections are treated as "no filter" (select all).
    - Invalid values that don't exist in the data simply match nothing,
      handled gracefully (no exceptions).
    """
    if df is None or df.empty:
        return df

    filtered = df.copy()

    if colleges:
        filtered = filtered[filtered["College"].isin(colleges)]
    if departments:
        filtered = filtered[filtered["Department"].isin(departments)]
    if grad_years:
        filtered = filtered[filtered["Graduation Year"].isin(grad_years)]
    if statuses:
        filtered = filtered[filtered["Placement Status"].isin(statuses)]
    if companies:
        filtered = filtered[filtered["Company"].isin(companies)]

    return filtered


# --------------------------------------------------------------------------
# Formatting helpers
# --------------------------------------------------------------------------
def fmt_lpa(value: Optional[float]) -> str:
    """Format a package figure in LPA (Lakhs Per Annum), handling NaN safely."""
    if value is None or pd.isna(value):
        return "₹0.00 LPA"
    return f"₹{value:,.2f} LPA"


def fmt_pct(value: Optional[float]) -> str:
    if value is None or pd.isna(value):
        return "0.0%"
    return f"{value:.1f}%"


def fmt_int(value: Optional[float]) -> str:
    if value is None or pd.isna(value):
        return "0"
    return f"{int(value):,}"


# --------------------------------------------------------------------------
# Export helpers
# --------------------------------------------------------------------------
def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def to_excel_bytes(df: pd.DataFrame, sheet_name: str = "Placements") -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        (df if not df.empty else pd.DataFrame({"Info": ["No data available"]})).to_excel(
            writer, index=False, sheet_name=sheet_name[:31] or "Sheet1"
        )
    buffer.seek(0)
    return buffer.getvalue()
