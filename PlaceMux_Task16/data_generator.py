"""
data_generator.py
------------------
Generates a large, realistic synthetic placement dataset for PlaceMux
(College Portal & Reporting API Foundations - Phase 2 / Task 16).

The generator is fully vectorized with NumPy/Pandas for performance and
deliberately injects a small, controlled amount of "messiness"
(missing values + duplicate rows) so that the Trust Layer / verification
module has real data quality issues to detect and report on.

Run directly to (re)build data/college_dataset.csv:
    python data_generator.py
"""

from __future__ import annotations

import os
import numpy as np
import pandas as pd

# --------------------------------------------------------------------------
# Reproducibility
# --------------------------------------------------------------------------
SEED = 42
rng = np.random.default_rng(SEED)

# --------------------------------------------------------------------------
# Reference / lookup data
# --------------------------------------------------------------------------
COLLEGES = [
    "PES University", "RV College of Engineering", "BMS College of Engineering",
    "MS Ramaiah Institute of Technology", "Dayananda Sagar College of Engineering",
    "VIT Vellore", "SRM Institute of Science and Technology",
    "Manipal Institute of Technology", "Thapar Institute of Engineering",
    "NIT Trichy", "NIT Warangal", "IIIT Hyderabad", "IIIT Bangalore",
    "Amity University", "Chandigarh University", "Lovely Professional University",
    "Jain University", "Christ University", "KIIT University", "SASTRA University",
]

DEPARTMENTS = [
    "Computer Science", "Information Technology", "Electronics & Communication",
    "Electrical Engineering", "Mechanical Engineering", "Civil Engineering",
    "Artificial Intelligence & Data Science", "Chemical Engineering",
    "Biotechnology", "Aerospace Engineering",
]

COURSES = {
    "Computer Science": ["B.Tech CSE", "M.Tech CSE"],
    "Information Technology": ["B.Tech IT", "M.Tech IT"],
    "Electronics & Communication": ["B.Tech ECE", "M.Tech ECE"],
    "Electrical Engineering": ["B.Tech EEE", "M.Tech Power Systems"],
    "Mechanical Engineering": ["B.Tech Mech", "M.Tech Thermal"],
    "Civil Engineering": ["B.Tech Civil", "M.Tech Structural"],
    "Artificial Intelligence & Data Science": ["B.Tech AI&DS", "M.Tech AI"],
    "Chemical Engineering": ["B.Tech Chemical"],
    "Biotechnology": ["B.Tech Biotech"],
    "Aerospace Engineering": ["B.Tech Aerospace"],
}

COMPANIES = [
    "TCS", "Infosys", "Wipro", "Accenture", "Cognizant", "Capgemini",
    "Amazon", "Microsoft", "Google", "IBM", "Deloitte", "HCLTech",
    "Tech Mahindra", "Goldman Sachs", "JP Morgan Chase", "Deutsche Bank",
    "Oracle", "SAP Labs", "Adobe", "Intel", "Qualcomm", "Cisco",
    "Flipkart", "Swiggy", "Zomato", "Paytm", "PhonePe", "Byju's",
    "EY", "PwC", "KPMG", "Mu Sigma", "ZS Associates", "Samsung R&D",
    "Bosch", "Siemens", "L&T Infotech", "Mindtree", "Hexaware",
]

RECRUITERS = [
    "Anita Sharma", "Ravi Kumar", "Priya Nair", "Vikram Singh", "Sneha Rao",
    "Arjun Mehta", "Kavya Reddy", "Rohan Gupta", "Divya Iyer", "Karan Malhotra",
    "Neha Joshi", "Sanjay Verma", "Pooja Desai", "Amit Patel", "Meera Pillai",
    "Rahul Chawla", "Ishita Bose", "Manish Agarwal", "Tanya Kapoor", "Suresh Menon",
]

PLACEMENT_OFFICERS = [
    "Dr. S. Raghunathan", "Dr. Kavitha Menon", "Prof. Arvind Rao",
    "Dr. Lakshmi Narayanan", "Prof. Deepak Sharma", "Dr. Fathima Beevi",
    "Prof. Manoj Tiwari", "Dr. Radhika Chandran", "Prof. Sunil D'Souza",
    "Dr. Geetha Krishnan",
]

LOCATIONS = [
    "Bengaluru", "Hyderabad", "Chennai", "Pune", "Mumbai", "Delhi NCR",
    "Kolkata", "Ahmedabad", "Coimbatore", "Kochi", "Jaipur", "Chandigarh",
]

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Krishna",
    "Ishaan", "Rohan", "Ananya", "Diya", "Saanvi", "Aadhya", "Kiara", "Myra",
    "Anika", "Navya", "Riya", "Isha", "Rahul", "Karthik", "Sanjay", "Deepak",
    "Meera", "Pooja", "Neha", "Divya", "Sneha", "Priya", "Nikhil", "Varun",
    "Akash", "Harsha", "Bhavya", "Chetan", "Farhan", "Gaurav", "Hitesh", "Ipsita",
]
LAST_NAMES = [
    "Sharma", "Verma", "Iyer", "Nair", "Reddy", "Rao", "Gupta", "Malhotra",
    "Singh", "Kumar", "Patel", "Menon", "Joshi", "Chawla", "Bose", "Agarwal",
    "Kapoor", "Pillai", "Desai", "Mehta", "Krishnan", "Chandran", "D'Souza",
    "Narayanan", "Raghavan", "Bhat", "Shetty", "Yadav", "Mishra", "Tripathi",
]

GRAD_YEARS = [2021, 2022, 2023, 2024, 2025, 2026]

# --------------------------------------------------------------------------
# Core generation
# --------------------------------------------------------------------------
def _pick(options, size, p=None):
    return rng.choice(options, size=size, p=p)


def generate_dataset(n_records: int = 32000) -> pd.DataFrame:
    """Generate n_records synthetic placement rows as a DataFrame."""

    student_ids = [f"STU{100000 + i}" for i in range(n_records)]

    first = _pick(FIRST_NAMES, n_records)
    last = _pick(LAST_NAMES, n_records)
    names = [f"{f} {l}" for f, l in zip(first, last)]

    colleges = _pick(COLLEGES, n_records)
    departments = _pick(DEPARTMENTS, n_records)

    # Course depends on department
    courses = np.empty(n_records, dtype=object)
    for dept in DEPARTMENTS:
        mask = departments == dept
        n = mask.sum()
        if n > 0:
            courses[mask] = _pick(COURSES[dept], n)

    cgpa = np.round(rng.normal(loc=7.4, scale=0.9, size=n_records), 2)
    cgpa = np.clip(cgpa, 4.0, 10.0)

    grad_years = _pick(GRAD_YEARS, n_records, p=[0.12, 0.15, 0.18, 0.2, 0.2, 0.15])
    locations = _pick(LOCATIONS, n_records)
    officers = _pick(PLACEMENT_OFFICERS, n_records)

    # Placement status probability increases with CGPA (realistic correlation)
    base_prob = 0.35 + (cgpa - 7.4) * 0.12
    base_prob = np.clip(base_prob, 0.08, 0.92)

    status_roll = rng.random(n_records)
    placement_status = np.where(status_roll < base_prob, "Placed", "Not Placed")

    # A slice of "Not Placed" becomes "In Progress" / "Not Eligible"
    not_placed_mask = placement_status == "Not Placed"
    sub_roll = rng.random(n_records)
    placement_status = np.where(
        not_placed_mask & (sub_roll < 0.25), "In Progress", placement_status
    )
    placement_status = np.where(
        not_placed_mask & (sub_roll >= 0.25) & (sub_roll < 0.40),
        "Not Eligible", placement_status
    )

    placed_mask = placement_status == "Placed"
    n_placed = placed_mask.sum()

    companies = np.full(n_records, "", dtype=object)
    companies[placed_mask] = _pick(COMPANIES, n_placed)

    recruiters = np.full(n_records, "", dtype=object)
    recruiters[placed_mask] = _pick(RECRUITERS, n_placed)

    # Package (LPA) correlated loosely with CGPA, with company-tier noise
    base_package = 3.5 + (cgpa - 4.0) * 1.35
    noise = rng.normal(0, 2.2, size=n_records)
    package = np.round(np.clip(base_package + noise, 2.4, 55.0), 2)
    package_final = np.where(placed_mask, package, np.nan)

    # Offer dates spread across placement seasons (Aug - May) per grad year
    offer_dates = np.full(n_records, pd.NaT, dtype=object)
    for gy in GRAD_YEARS:
        mask = (grad_years == gy) & placed_mask
        n = mask.sum()
        if n == 0:
            continue
        start = pd.Timestamp(f"{gy - 1}-08-01")
        end = pd.Timestamp(f"{gy}-05-31")
        days_range = (end - start).days
        offsets = rng.integers(0, max(days_range, 1), size=n)
        dates = start + pd.to_timedelta(offsets, unit="D")
        offer_dates[mask] = dates

    df = pd.DataFrame({
        "Student ID": student_ids,
        "Student Name": names,
        "College": colleges,
        "Department": departments,
        "Course": courses,
        "CGPA": cgpa,
        "Placement Status": placement_status,
        "Company": companies,
        "Package": package_final,
        "Offer Date": offer_dates,
        "Recruiter": recruiters,
        "Placement Officer": officers,
        "Graduation Year": grad_years,
        "Location": locations,
    })

    # Blank strings -> NaN for cleanliness where not placed
    df.loc[df["Company"] == "", "Company"] = np.nan
    df.loc[df["Recruiter"] == "", "Recruiter"] = np.nan
    df["Offer Date"] = pd.to_datetime(df["Offer Date"], errors="coerce")

    # ----------------------------------------------------------------
    # Inject controlled data-quality issues (for the Trust Layer demo)
    # ----------------------------------------------------------------
    # 1. Missing values: randomly blank out ~1.5% of CGPA and ~1% of Location
    miss_idx_cgpa = rng.choice(n_records, size=int(n_records * 0.015), replace=False)
    df.loc[miss_idx_cgpa, "CGPA"] = np.nan

    miss_idx_loc = rng.choice(n_records, size=int(n_records * 0.01), replace=False)
    df.loc[miss_idx_loc, "Location"] = np.nan

    miss_idx_officer = rng.choice(n_records, size=int(n_records * 0.008), replace=False)
    df.loc[miss_idx_officer, "Placement Officer"] = np.nan

    # 2. Duplicate rows: duplicate ~0.5% of rows verbatim (simulates export glitches)
    dup_count = max(int(n_records * 0.005), 1)
    dup_rows = df.sample(n=dup_count, random_state=SEED)
    df = pd.concat([df, dup_rows], ignore_index=True)

    # Shuffle final dataset
    df = df.sample(frac=1, random_state=SEED).reset_index(drop=True)

    return df


def save_dataset(path: str = "data/college_dataset.csv", n_records: int = 32000) -> pd.DataFrame:
    df = generate_dataset(n_records=n_records)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_csv(path, index=False)
    print(f"[data_generator] Generated {len(df):,} records -> {path}")
    return df


if __name__ == "__main__":
    save_dataset()
