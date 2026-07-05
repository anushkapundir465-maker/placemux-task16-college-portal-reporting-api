"""
app.py
------
Entry point for the PlaceMux College Dashboard (Phase 2, Task 16).

Run with:
    streamlit run app.py

This file intentionally stays thin — all UI logic lives in dashboard.py,
all analytics in analytics.py, all mock API endpoints in reporting_api.py,
and all shared helpers in utils.py. This keeps the project modular and
each concern independently testable.
"""

import os
import sys

# Ensure the project root is importable regardless of the working directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dashboard import render_dashboard  # noqa: E402

if __name__ == "__main__":
    render_dashboard()
else:
    # Streamlit imports this module as __main__ when run via `streamlit run app.py`,
    # but guard here too in case it's ever imported as a package module.
    render_dashboard()
