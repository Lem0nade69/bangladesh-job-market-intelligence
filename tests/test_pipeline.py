"""Parser unit tests + an offline end-to-end run on SYNTHETIC rows. Run: pytest -q"""

import numpy as np
import pandas as pd
import pytest

from src import config
from src.collection.bdjobs_collector import to_schema
from src.preprocessing import parsers as P
from src.preprocessing.taxonomy import extract_skills, standardise_title
from tests.synthetic import make_raw


# ----------------------------------------------------------------- parsers --
@pytest.mark.parametrize("raw,lo,hi,cur,period", [
    ("Tk. 25000 - 35000 (Monthly)", 25000, 35000, "BDT", "Monthly"),
    ("Tk. 30,000 (Monthly)", 30000, 30000, "BDT", "Monthly"),
    ("Tk 25-35k", 25000, 35000, "BDT", "Monthly"),
    ("Tk. 1.2 lac - 1.5 lac", 120000, 150000, "BDT", "Monthly"),
    ("USD 800 - 1200 (Monthly)", 800, 1200, "USD", "Monthly"),
    ("Tk. 600000 - 900000 (Yearly)", 600000, 900000, "BDT", "Yearly"),
])
def test_salary(raw, lo, hi, cur, period):
    s = P.parse_salary(raw)
    assert s["Salary_Disclosed"] and (s["Minimum_Salary"], s["Maximum_Salary"]) == (lo, hi)
    assert s["Salary_Currency"] == cur and s["Salary_Period"] == period


@pytest.mark.parametrize("raw", ["Negotiable", "As per company policy", "", None])
def test_salary_not_disclosed(raw):
    assert not P.parse_salary(raw)["Salary_Disclosed"]


def test_monthly_conversion():
    assert P.to_monthly_bdt(1200000, "BDT", "Yearly") == 100000
    assert P.to_monthly_bdt(1000, "USD", "Monthly") == round(1000 * config.USD_TO_BDT)


@pytest.mark.parametrize("raw,mn,mx,fresher", [
    ("At least 3 years", 3, np.nan, False), ("2 to 5 years", 2, 5, False),
    ("Up to 2 years", 0, 2, True), ("Freshers are encouraged to apply", 0, np.nan, True),
])
def test_experience(raw, mn, mx, fresher):
    e = P.parse_experience(raw)
    assert e["Minimum_Experience"] == mn and e["Fresher_Allowed"] == fresher
    assert (np.isnan(mx) and np.isnan(e["Maximum_Experience"])) or e["Maximum_Experience"] == mx


def test_experience_level():
    assert P.experience_level(0, "Officer", False) == "Entry"
    assert P.experience_level(3, "Senior Officer", False) == "Mid"      # years beat title
    assert P.experience_level(np.nan, "Senior Engineer", False) == "Senior"


def test_education_minimum():
    assert P.parse_education("HSC or Bachelor degree") == "HSC"
    assert P.parse_education("MBA in Finance") == "Masters"
    assert P.parse_education("BSc in CSE/EEE") == "Bachelors"


@pytest.mark.parametrize("raw,loc,div", [
    ("Dhaka (Gulshan)", "Dhaka", "Dhaka"), ("Chittagong", "Chattogram", "Chattogram"),
    ("Tongi", "Gazipur", "Dhaka"), ("Dhaka, Sylhet", "Dhaka", "Multiple"),
    ("Anywhere in Bangladesh", "Anywhere in Bangladesh", "Multiple"), ("Dubai, UAE", "Overseas", "Overseas"),
])
def test_location(raw, loc, div):
    r = P.parse_location(raw)
    assert (r["Location"], r["Division"]) == (loc, div)


def test_work_mode():
    assert P.parse_work_mode("Work from home") == "Remote"
    assert P.parse_work_mode("Hybrid (3 days office)") == "Hybrid"
    assert P.parse_work_mode("") == "Not stated"


def test_titles_and_skills():
    assert standardise_title("Sr. Data Analyst (Power BI)")[0] == "Data Analyst"
    assert standardise_title("Full Stack Developer (React/Node)")[0] == "Full Stack Developer"
    assert standardise_title("Accounts Executive") == ("Accounts / Finance", False)
    s = extract_skills("Python, SQL, R and Power BI. JavaScript a plus. Grade C pass.")
    assert {"Python", "SQL", "R", "Power BI", "JavaScript"} <= set(s)
    assert "Java" not in s and "C" not in s


# --------------------------------------------------------------- end-to-end --
def test_end_to_end_on_synthetic(tmp_path, monkeypatch):
    for name in ["DATA", "INTERIM", "PROCESSED", "VISUALS", "REPORTS"]:
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    (tmp_path / "data" / "manual").mkdir(parents=True)
    monkeypatch.setattr(config, "DATA", tmp_path / "data")
    config.INTERIM.mkdir(parents=True)

    interim = to_schema(make_raw(), "TEST")
    assert "emails" not in interim.columns
    interim.to_csv(config.INTERIM / "bdjobs_TEST.csv", index=False)

    from src.preprocessing import clean
    df = clean.run()
    assert len(df) == 401
    assert df["Is_Duplicate"].sum() == 1
    pub = pd.read_csv(config.PROCESSED / "jobs_public.csv")
    assert "Job_Description" not in pub.columns
    assert (config.REPORTS / "cleaning_report.md").exists()

    from src.analysis import eda
    eda.run()
    pngs = list(config.VISUALS.glob("*.png"))
    assert len(pngs) >= 12
    assert (config.REPORTS / "findings_auto.md").exists()


# ------------------------------------------------- secondary-dataset import --
def test_import_cleaned_bdjobs_collapses_category_copies():
    from src.collection.import_cleaned_bdjobs import DEDUP_KEY, to_schema
    base = {"jobtitle": "Accounts Officer", "companyname": "Alpha Ltd", "publishdate": "2026-06-10 05:00:00+00:00",
            "deadline": "2026-06-30", "location": "Dhaka", "vacancies": 2.0, "edurec": "BBA in Accounting",
            "experience_clean": "at least 2 years", "salary_minsalary": 25000, "salary_maxsalary": 30000.0,
            "jobtype": "FullTime", "workplace": "Office", "cat_id": 1, "jobdescription": "BBA in Accounting"}
    private = dict(base, jobtitle="Driver", companyname="Posted by Some Person", cat_id=0,
                   salary_minsalary=0, salary_maxsalary=0.0, workplace="Home,Office")
    # the source repeats each posting once per category label
    raw = pd.DataFrame([dict(r, job_category=c) for r in (base, private) for c in ("A", "B", "C")])
    uniq = raw.drop_duplicates(DEDUP_KEY)
    out = to_schema(uniq)
    assert len(out) == 2
    acc = out[out.Job_Title == "Accounts Officer"].iloc[0]
    assert acc.Salary_Raw == "Tk. 25000 - 30000 (Monthly)" and acc.Work_Mode == "On-site"
    assert acc.Source_Category == "Accounting/Finance" and pd.isna(acc.Job_Description)
    drv = out[out.Job_Title == "Driver"].iloc[0]
    assert drv.Company_Name == "Confidential"          # private individual never stored
    assert pd.isna(drv.Salary_Raw) and drv.Work_Mode == "Hybrid"
    assert "Some Person" not in out.to_csv()
