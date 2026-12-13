"""
Import the secondary dataset `Cleaned_BDJobs.csv` into the project schema.

What this file is (established by data_audit(); numbers from the copy analysed 2026-11-29):
  * 231,112 rows, but only ~5,236 unique postings: each posting is repeated ~44
    times, once with each of the 45 `job_category` labels. `job_category` and
    `label` are therefore artefacts (they look like rebalancing for an ML task)
    and are NOT used.
  * `cat_id` is constant within each posting -> the real BDJobs category code.
    The file has no names for the codes, so CATEGORY_NAMES below were assigned
    by the author from the most frequent job titles in each code.
  * A single snapshot of live listings: earliest deadline = 2026-06-15 and latest
    publish time = 2026-06-15 07:52 UTC, so it was collected on ~15 June 2026.
  * `jobdescription` duplicates `edurec` (education/requirements) in most rows;
    only ~900 postings carry real description text.
  * No job IDs or URLs. `salary_* = 0` means "not disclosed".
    `salary_isnegotiable` / `salary_hidesalary` are always False -> unusable.
  * Short ads (cat_id 0) often name a private individual as poster
    ("Posted by <name>"); those names are replaced with "Confidential".

Usage:
    python -m src.collection.import_cleaned_bdjobs --path path/to/Cleaned_BDJobs.csv
Writes data/interim/cleaned_bdjobs_2026-06-15.csv and reports/source_dataset_audit.md
"""

from __future__ import annotations

import argparse
import hashlib
import html
import re
from pathlib import Path

import numpy as np
import pandas as pd

from src import config
from src.collection.schema import COLUMNS

SNAPSHOT_ID = "2026-06-15"
COLLECTION_DATE = "2026-06-15"   # inferred, see module docstring
SOURCE = "bdjobs.com (via secondary dataset Cleaned_BDJobs.csv)"

DEDUP_KEY = ["jobtitle", "companyname", "publishdate", "deadline", "location", "vacancies",
             "edurec", "experience_clean", "salary_minsalary", "salary_maxsalary",
             "jobtype", "workplace"]

# cat_id -> name. Assigned by the author from each code's most frequent titles
# (see reports/source_dataset_audit.md). 1-29 = BDJobs functional categories,
# 61-92 = BDJobs skilled / blue-collar categories.
CATEGORY_NAMES = {
    -10: "Other (uncoded)", 0: "Short ads (uncategorised)",
    1: "Accounting/Finance", 2: "Bank/Non-Bank Fin. Institution", 3: "Supply Chain/Procurement",
    4: "Education/Training", 5: "Engineer/Architect", 6: "Garments/Textile",
    7: "General Management/Admin", 8: "IT/Telecommunication", 9: "Marketing/Sales",
    10: "Digital Marketing/Media", 11: "Healthcare/Medical", 12: "NGO/Development",
    13: "Research/Consultancy", 14: "Receptionist/PS", 15: "Data Entry/Operator/BPO",
    16: "Customer Service/Call Centre", 17: "HR/Org. Development", 18: "Design/Creative",
    19: "Production/Operation", 20: "Hospitality/Travel/Tourism", 21: "Overseas jobs",
    22: "Law/Legal", 24: "Security/Support Service", 26: "Agro (Plant/Animal/Fisheries)",
    27: "Commercial/Service Sales", 28: "Regulatory/Company Secretary", 29: "Pharmaceutical",
    61: "Computer Operator", 62: "Technician", 63: "Nurse", 64: "Waiter/Restaurant Staff",
    65: "Medical Technologist", 66: "Electrician", 67: "Driver", 68: "Chef/Cook",
    69: "Caretaker/Housekeeping", 70: "Security Guard", 71: "Graphic Designer", 72: "Welder",
    74: "Sewing Operator", 75: "Labour/Construction Worker", 76: "Machine Operator",
    77: "Delivery Man", 78: "Garments/Machine Technician", 79: "Office Assistant/Peon",
    80: "Cleaner", 81: "Gardener", 82: "Carpenter", 83: "Showroom Salesman",
    84: "Sales Representative", 85: "Religious Services", 86: "Fitness Trainer",
    87: "Interpreter/Translator", 88: "Beautician", 89: "Fire Safety", 90: "Boiler Operator",
    91: "Caregiver", 92: "Physiotherapist",
}


def category_group(cat_id: int) -> str:
    if cat_id >= 61:
        return "Skilled / blue-collar"
    if cat_id >= 1:
        return "Professional / functional"
    return "Uncategorised"


def strip_html(text) -> str | None:
    if not isinstance(text, str):
        return None
    t = html.unescape(re.sub(r"<[^>]+>", " ", text))
    t = re.sub(r"\s+", " ", t).strip()
    return None if t.lower() in ("", "not specified", "description not provided") else t


def data_audit(raw: pd.DataFrame, uniq: pd.DataFrame) -> str:
    cats_per_posting = raw.groupby(DEDUP_KEY)["job_category"].nunique()
    catid_per_posting = raw.groupby(DEDUP_KEY)["cat_id"].nunique()
    pub = pd.to_datetime(uniq["publishdate"], utc=True)
    dl = pd.to_datetime(uniq["deadline"])
    desc_real = ((uniq["jobdescription"] != uniq["edurec"]) &
                 (uniq["jobdescription"] != "Description Not Provided")).sum()
    top = (uniq.groupby("cat_id")["jobtitle"]
           .agg(lambda s: "; ".join(s.value_counts().head(4).index.str[:30])))
    rows = "\n".join(f"| {c} | {CATEGORY_NAMES.get(c, '?')} | {(uniq['cat_id'] == c).sum()} | {t} |"
                     for c, t in top.items())
    return f"""# Source dataset audit: Cleaned_BDJobs.csv
_Generated by `src/collection/import_cleaned_bdjobs.py`._

**Origin:** a secondary dataset supplied by the project author; publisher and licence are **to be confirmed**.
It contains BDJobs listings, but it was not collected by this project's collector.

| Check | Result |
|---|---|
| Rows in file | {len(raw):,} |
| Fully identical rows | {int(raw.duplicated().sum()):,} |
| **Unique postings** (key: {", ".join(DEDUP_KEY[:5])} …) | **{len(uniq):,}** |
| `job_category` labels per unique posting (median) | {cats_per_posting.median():.0f} of {raw['job_category'].nunique()} → column is an artefact, not used |
| `cat_id` values per unique posting (max) | {catid_per_posting.max()} → consistent; used as the real category |
| Publish dates | {pub.min():%Y-%m-%d} to {pub.max():%Y-%m-%d %H:%M} UTC ({(pub >= "2026-05-01").mean():.0%} in May–June 2026) |
| Deadlines | {dl.min():%Y-%m-%d} to {dl.max():%Y-%m-%d} → snapshot of ads live on ~15 June 2026 |
| Postings with real description text | {desc_real:,} ({desc_real / len(uniq):.0%}); the rest repeat the education field or say "Description Not Provided" |
| Salary disclosed (min > 0) | {(uniq['salary_minsalary'] > 0).mean():.1%} |
| `salary_isnegotiable`, `salary_hidesalary` | always False → unusable |
| Job IDs / URLs | not present → `Job_ID` is a hash of the posting key |
| Posters named as private individuals | {uniq['companyname'].str.startswith('Posted by').sum()} → replaced with "Confidential" |

## Category codes (names assigned by the author from the most frequent titles)
| cat_id | Name used | Postings | Most frequent titles |
|---|---|---|---|
{rows}
"""


def to_schema(uniq: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in uniq.iterrows():
        key = "|".join(str(r[k]) for k in DEDUP_KEY)
        hid = hashlib.md5(key.encode()).hexdigest()[:12]
        edu = strip_html(r["edurec"])
        desc = r["jobdescription"] if r["jobdescription"] != r["edurec"] else None
        desc = strip_html(desc)
        company = str(r["companyname"]).strip()
        if company.lower().startswith("posted by"):
            company = "Confidential"          # private individuals: never stored by name
        lo = r["salary_minsalary"] if r["salary_minsalary"] and r["salary_minsalary"] > 0 else None
        hi = r["salary_maxsalary"] if pd.notna(r["salary_maxsalary"]) and r["salary_maxsalary"] > 0 else None
        salary = (f"Tk. {int(lo)}" + (f" - {int(hi)}" if hi and hi != lo else "") + " (Monthly)") if lo or hi else None
        if not lo and hi:
            salary = f"Tk. {int(hi)} (Monthly)"
        wp = {"Office": "On-site", "Home": "Remote", "Home,Office": "Hybrid",
              "Office,Home": "Hybrid"}.get(r["workplace"], None)
        exp = None if r["experience_clean"] == "not specified" else r["experience_clean"]
        # Fingerprint uses the ORIGINAL poster and location (hashed, never stored), so that
        # anonymised ads from different individuals are not mistaken for duplicates.
        norm = re.sub(r"\W+", " ", f"{r['jobtitle']} {r['companyname']} {r['location']} "
                                   f"{edu or ''} {desc or ''}".lower())
        rec = {c: None for c in COLUMNS}
        rec.update({
            "Job_ID": f"CB_{hid}", "Source_Job_ID": hid, "Source_Website": SOURCE,
            "Original_Job_URL": None, "Collection_Date": COLLECTION_DATE,
            "Collection_Method": "secondary_dataset", "Snapshot_ID": SNAPSHOT_ID,
            "Content_Hash": hashlib.md5(norm.encode()).hexdigest(),
            "Job_Title": r["jobtitle"], "Company_Name": company,
            "Source_Category": CATEGORY_NAMES.get(int(r["cat_id"]), f"Code {r['cat_id']}"),
            "Vacancies": r["vacancies"], "Location_Raw": r["location"],
            "Employment_Type": r["jobtype"], "Work_Mode": wp, "Experience_Raw": exp,
            "Salary_Raw": salary, "Education_Raw": edu, "Job_Description": desc,
            "Posting_Date": str(r["publishdate"])[:10], "Application_Deadline": r["deadline"],
            "Missing_Notes": None if desc else "no description in source",
        })
        rec["Category_Group"] = category_group(int(r["cat_id"]))
        rec["Source_Cat_ID"] = int(r["cat_id"])
        rows.append(rec)
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", required=True, type=Path)
    a = ap.parse_args()
    raw = pd.read_csv(a.path, low_memory=False)
    uniq = raw.drop_duplicates(DEDUP_KEY).copy()
    print(f"{len(raw):,} rows -> {len(uniq):,} unique postings")
    config.REPORTS.mkdir(exist_ok=True)
    (config.REPORTS / "source_dataset_audit.md").write_text(data_audit(raw, uniq), encoding="utf-8")
    df = to_schema(uniq)
    config.INTERIM.mkdir(parents=True, exist_ok=True)
    out = config.INTERIM / f"cleaned_bdjobs_{SNAPSHOT_ID}.csv"
    df.to_csv(out, index=False)
    print(f"Saved -> {out.relative_to(config.REPO_ROOT)}; audit -> reports/source_dataset_audit.md")


if __name__ == "__main__":
    main()
