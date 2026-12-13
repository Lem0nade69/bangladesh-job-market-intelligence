"""
Dataset schema for the Bangladesh Job Market Intelligence project.

Design principle: keep the RAW text the source gave us next to every value we
derive from it. Cleaning (Phase 3) fills the derived columns; nothing raw is
ever overwritten, so every number in the analysis can be traced back.

Usage:
    from src.collection.schema import COLUMNS, validate
    problems = validate(df)
"""

from __future__ import annotations

import pandas as pd

# name -> (dtype, required_at_collection, description)
COLUMNS: dict[str, tuple[str, bool, str]] = {
    # --- Identity & provenance -------------------------------------------
    "Job_ID":                 ("string", True,  "Our ID: <source_code>_<source_job_id>, e.g. BDJ_1546294"),
    "Source_Job_ID":          ("string", True,  "The ID the source site uses"),
    "Source_Website":         ("string", True,  "bdjobs.com, company career page, ..."),
    "Original_Job_URL":       ("string", False, "Public URL of the posting (required for own collection; absent in secondary datasets)"),
    "Collection_Date":        ("date",   True,  "Date we collected the record (YYYY-MM-DD)"),
    "Collection_Method":      ("string", True,  "api_public / html_public / manual"),
    "Snapshot_ID":            ("string", True,  "Which collection run, e.g. 2026-W48"),
    "Content_Hash":           ("string", True,  "Hash of normalised title+company+description; used for duplicates"),

    # --- Core posting fields ------------------------------------------------
    "Job_Title":              ("string", True,  "Title exactly as posted"),
    "Job_Title_Std":          ("string", False, "Standardised title (Phase 3)"),
    "Company_Name":           ("string", False, "As posted; may be 'Confidential' / anonymous"),
    "Company_Anonymous":      ("bool",   False, "True when employer is hidden"),
    "Source_Category":        ("string", False, "Category label the site itself assigns"),
    "Source_Cat_ID":          ("Int64",  False, "Numeric category code from the source, if any"),
    "Category_Group":         ("string", False, "Professional / functional, Skilled / blue-collar, Uncategorised"),
    "Industry":               ("string", False, "Our industry class (Phase 3)"),
    "Vacancies":              ("Int64",  False, "Number of positions, if stated"),

    # --- Location / work arrangement ---------------------------------------
    "Location_Raw":           ("string", False, "Location text as posted"),
    "Location":               ("string", False, "Standardised district/city (Phase 3)"),
    "Division":               ("string", False, "Administrative division (Phase 3)"),
    "Employment_Type":        ("string", False, "Full-time / Part-time / Contract / Internship"),
    "Work_Mode":              ("string", False, "On-site / Hybrid / Remote / Not stated"),

    # --- Experience ----------------------------------------------------------
    "Experience_Raw":         ("string", False, "e.g. 'At least 3 years', '2 to 5 years'"),
    "Minimum_Experience":     ("float",  False, "Years (Phase 3)"),
    "Maximum_Experience":     ("float",  False, "Years (Phase 3)"),
    "Experience_Level":       ("string", False, "Entry / Mid / Senior / Not stated (Phase 3)"),
    "Fresher_Allowed":        ("bool",   False, "Posting explicitly accepts fresh graduates"),

    # --- Salary --------------------------------------------------------------
    "Salary_Raw":             ("string", False, "e.g. 'Tk. 30000 - 45000 (Monthly)', 'Negotiable'"),
    "Salary_Disclosed":       ("bool",   False, "False for Negotiable / not mentioned"),
    "Minimum_Salary":         ("float",  False, "Numeric, in Salary_Currency per Salary_Period"),
    "Maximum_Salary":         ("float",  False, ""),
    "Salary_Currency":        ("string", False, "BDT / USD"),
    "Salary_Period":          ("string", False, "Monthly / Yearly / Hourly"),
    "Salary_Monthly_BDT_Min": ("float",  False, "Normalised to monthly BDT (Phase 3)"),
    "Salary_Monthly_BDT_Max": ("float",  False, ""),

    # --- Requirements --------------------------------------------------------
    "Education_Raw":          ("string", False, "Education text as posted"),
    "Education_Requirements": ("string", False, "Normalised minimum degree (Phase 3)"),
    "Fields_Of_Study":        ("string", False, "Pipe-separated disciplines named in the education requirement"),
    "Required_Skills":        ("string", False, "Pipe-separated, e.g. 'python|sql|excel'"),
    "Preferred_Skills":       ("string", False, "Pipe-separated"),
    "Job_Description":        ("string", False, "Full text. LOCAL ONLY - never committed to GitHub"),

    # --- Dates ---------------------------------------------------------------
    "Posting_Date":           ("date",   False, "Date published, if shown"),
    "Application_Deadline":   ("date",   False, "Deadline, if shown"),

    # --- Quality flags (Phase 3) -------------------------------------------
    "Is_Duplicate":           ("bool",   False, "True for every copy after the first"),
    "Duplicate_Group_ID":     ("string", False, "Shared by all copies of the same ad"),
    "Missing_Notes":          ("string", False, "Free text on what the source did not provide"),

    # --- Derived in Phase 3 (cleaning) -------------------------------------
    "Is_IT_Role":             ("bool",   False, "Job_Title_Std is an IT / data family"),
    "Industry_Basis":         ("string", False, "How Industry was decided: site_category / company_name / title_family / none"),
    "Is_Overseas":            ("bool",   False, "Job located outside Bangladesh"),
    "Is_Bangla":              ("bool",   False, "Posting mainly written in Bangla"),
    "Has_Requirement_Text":   ("bool",   False, "Posting has description or education text beyond a bare degree name"),
    "Salary_Mid_Monthly_BDT": ("float",  False, "Midpoint of the normalised monthly range"),
    "Salary_Flag":            ("string", False, "ok / implausible / high_outlier / low_outlier / not_disclosed"),
    "Is_Repost_Suspect":      ("bool",   False, "Same title+company+location as an earlier ad with a different ID"),
    "First_Seen":             ("date",   False, "First snapshot date the Job_ID appeared"),
    "Last_Seen":              ("date",   False, "Last snapshot date the Job_ID appeared"),
    "Snapshots_Seen":         ("Int64",  False, "Number of snapshots containing the Job_ID"),
}

REQUIRED = [c for c, (_, req, _) in COLUMNS.items() if req]

# Never stored, even if a page shows them (recruiter personal data)
FORBIDDEN_FIELDS = ["contact_email", "contact_phone", "recruiter_name"]


def empty_frame() -> pd.DataFrame:
    """An empty DataFrame with every schema column, in order."""
    return pd.DataFrame(columns=list(COLUMNS))


def validate(df: pd.DataFrame) -> list[str]:
    """Return a list of human-readable problems. Empty list = passes."""
    problems: list[str] = []

    missing_cols = [c for c in COLUMNS if c not in df.columns]
    if missing_cols:
        problems.append(f"Missing columns: {missing_cols}")
    extra = [c for c in df.columns if c not in COLUMNS]
    if extra:
        problems.append(f"Unexpected columns (add to schema or drop): {extra}")

    for col in REQUIRED:
        if col in df.columns:
            n_null = df[col].isna().sum() + (df[col].astype(str).str.strip() == "").sum()
            if n_null:
                problems.append(f"Required column '{col}' has {n_null} empty values")

    if "Job_ID" in df.columns:
        # Same Job_ID may legitimately recur across snapshots, not within one
        key = ["Job_ID", "Snapshot_ID"] if "Snapshot_ID" in df.columns else ["Job_ID"]
        dup = df.duplicated(subset=key).sum()
        if dup:
            problems.append(f"{dup} repeated {key} combinations")

    if "Original_Job_URL" in df.columns:
        # Secondary datasets may lack URLs; they are documented instead.
        own = df["Collection_Method"].astype(str) != "secondary_dataset" if "Collection_Method" in df.columns else True
        bad = own & ~df["Original_Job_URL"].astype(str).str.match(r"^https?://")
        if bad.any():
            problems.append(f"{int(bad.sum())} rows with a non-http(s) Original_Job_URL")

    if {"Minimum_Salary", "Maximum_Salary"} <= set(df.columns):
        lo = pd.to_numeric(df["Minimum_Salary"], errors="coerce")
        hi = pd.to_numeric(df["Maximum_Salary"], errors="coerce")
        inverted = (lo > hi).sum()
        if inverted:
            problems.append(f"{inverted} rows where Minimum_Salary > Maximum_Salary")

    for col in FORBIDDEN_FIELDS:
        if col in df.columns:
            problems.append(f"Forbidden personal-data column present: {col}")

    return problems


if __name__ == "__main__":
    print(f"{len(COLUMNS)} columns, {len(REQUIRED)} required at collection time:")
    for name, (dtype, req, desc) in COLUMNS.items():
        flag = "*" if req else " "
        print(f" {flag} {name:24} {dtype:7} {desc}")
