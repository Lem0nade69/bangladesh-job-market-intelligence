"""
Phase 2 - Collect a snapshot of public BDJobs postings.

Engine: python-jobspy (MIT licence, github.com/speedyapply/JobSpy), which reads
the same public JSON endpoints the bdjobs.com website itself uses. No login.
We add the ethics layer around it:

  * robots.txt is checked on every BDJobs host before anything is requested;
    if a host refuses us, is unreachable, or disallows the paths, we STOP.
  * one small batch at a time, with a pause between batches;
  * an honest User-Agent (set yours in src/config.py);
  * no proxies, no CAPTCHA solving, no login;
  * recruiter e-mail addresses are dropped before anything is saved.

Outputs
  data/raw/bdjobs/<snapshot>/batch_XXX.csv   every batch exactly as received
  data/interim/bdjobs_<snapshot>.csv          mapped to our schema (one row per posting)
  data/raw/bdjobs/<snapshot>/run_log.json     what was requested, when, how many rows

Usage (repo root, venv active):
    python -m src.collection.bdjobs_collector --pilot          # ~50 postings, try first
    python -m src.collection.bdjobs_collector                  # full snapshot
    python -m src.collection.bdjobs_collector --max 800
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from datetime import date, datetime
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests

from src import config
from src.collection.schema import COLUMNS

BDJOBS_HOSTS = ["https://bdjobs.com", "https://jobs.bdjobs.com", "https://api.bdjobs.com"]
PATHS_TO_CHECK = {"https://bdjobs.com": ["/h/jobs", "/h/details/1"],
                  "https://jobs.bdjobs.com": ["/"],
                  "https://api.bdjobs.com": ["/Jobs/api/JobSearch/GetJobSearch"]}

# Used only if a search with no keyword returns nothing. Broad terms that,
# together, cover BDJobs' functional categories. Results are de-duplicated by ID.
FALLBACK_TERMS = [
    "officer", "executive", "manager", "engineer", "assistant", "accounts", "sales",
    "marketing", "teacher", "developer", "software", "data", "hr", "admin", "doctor",
    "nurse", "driver", "merchandiser", "production", "quality", "supply chain",
    "customer service", "designer", "analyst", "intern", "technician", "electrical",
    "civil", "mechanical", "pharmacist", "bank", "ngo", "garments", "logistics",
]


# ------------------------------------------------------------------ robots --
def robots_gate(user_agent: str) -> list[dict]:
    """Return evidence rows; raise SystemExit if any host refuses us."""
    evidence, blocked = [], []
    for host in BDJOBS_HOSTS:
        url = f"{host}/robots.txt"
        try:
            r = requests.get(url, headers={"User-Agent": user_agent}, timeout=20)
            code = r.status_code
        except requests.RequestException as exc:
            code, r = None, None
            print(f"  {url}: unreachable ({type(exc).__name__})")
        rp = RobotFileParser()
        if code == 200:
            rp.parse(r.text.splitlines())
            verdict = "parsed"
        elif code is not None and 400 <= code < 500 and code not in (401, 403):
            rp.allow_all, verdict = True, "no robots.txt"
        else:
            rp.disallow_all, verdict = True, "refused/unreachable"
        for path in PATHS_TO_CHECK[host]:
            ok = rp.can_fetch(user_agent, host + path)
            evidence.append({"host": host, "path": path, "http": code, "verdict": verdict,
                             "allowed": ok, "checked_at": datetime.now().isoformat(timespec="seconds")})
            print(f"  robots {host}{path}: {verdict}, allowed={ok}")
            if not ok and verdict != "refused/unreachable":
                blocked.append(host + path)
            elif verdict == "refused/unreachable" and host == "https://bdjobs.com":
                blocked.append(host + path)
        time.sleep(1)
    if blocked:
        print("\nSTOP: robots.txt does not permit:", *blocked, sep="\n  ")
        print("Use a fallback source from docs/data_sources.md section 2.")
        sys.exit(2)
    return evidence


# -------------------------------------------------------------- collection --
def fetch_batch(term: str | None, offset: int, size: int) -> pd.DataFrame:
    from jobspy import scrape_jobs  # imported here so tests don't need it
    kwargs = dict(site_name=["bdjobs"], results_wanted=size, offset=offset,
                  fetch_description=True, user_agent=config.USER_AGENT, verbose=0)
    if term:
        kwargs["search_term"] = term
    try:
        return scrape_jobs(**kwargs)
    except TypeError:
        # Older jobspy without some keyword: retry with the minimum set.
        for k in ("fetch_description", "user_agent", "offset", "verbose"):
            kwargs.pop(k, None)
        return scrape_jobs(**kwargs)


def collect(max_rows: int, snapshot: str, pilot: bool) -> pd.DataFrame:
    out_dir = config.RAW / "bdjobs" / snapshot
    out_dir.mkdir(parents=True, exist_ok=True)
    log = {"snapshot": snapshot, "started": datetime.now().isoformat(timespec="seconds"),
           "user_agent": config.USER_AGENT, "batches": []}

    print("\n[1/3] robots.txt check")
    log["robots"] = robots_gate(config.USER_AGENT)

    print("\n[2/3] collecting")
    seen: dict[str, pd.Series] = {}
    terms: list[str | None] = [None] + ([] if pilot else FALLBACK_TERMS)
    batch_no = 0
    for term in terms:
        offset, empty_streak = 0, 0
        while len(seen) < max_rows:
            batch_no += 1
            try:
                df = fetch_batch(term, offset, config.BATCH_SIZE)
            except Exception as exc:  # network error, site change, block
                print(f"  batch {batch_no} failed: {type(exc).__name__}: {exc}")
                log["batches"].append({"term": term, "offset": offset, "error": str(exc)})
                if re.search(r"403|429|captcha|blocked", str(exc), re.I):
                    print("  Site is refusing requests -> stopping (we never bypass blocks).")
                    terms = []
                break
            df = df.drop(columns=[c for c in df.columns if "email" in c.lower()], errors="ignore")
            df.to_csv(out_dir / f"batch_{batch_no:03d}.csv", index=False)
            new = 0
            for _, row in df.iterrows():
                key = str(row.get("id") or row.get("job_url"))
                if key not in seen:
                    seen[key] = row.assign(search_term=term or "(all)")
                    new += 1
            log["batches"].append({"term": term, "offset": offset, "rows": len(df), "new": new,
                                   "at": datetime.now().isoformat(timespec="seconds")})
            print(f"  term={term or '(all)':16} offset={offset:4} got={len(df):3} new={new:3} total={len(seen)}")
            if len(df) == 0 or new == 0:
                empty_streak += 1
            if len(df) == 0 or empty_streak >= 2:
                break
            offset += len(df)
            time.sleep(config.SECONDS_BETWEEN_REQUESTS)
            if pilot and len(seen) >= max_rows:
                break
        if len(seen) >= max_rows or not terms:
            break
        if term is None and len(seen) >= max_rows * 0.8:
            break  # the no-keyword search already covers the market

    log["finished"] = datetime.now().isoformat(timespec="seconds")
    log["rows"] = len(seen)
    (out_dir / "run_log.json").write_text(json.dumps(log, indent=2, default=str))
    return pd.DataFrame(list(seen.values()))


# ----------------------------------------------------------------- mapping --
def _get(row: pd.Series, *names):
    for n in names:
        if n in row and pd.notna(row[n]) and str(row[n]).strip() not in ("", "nan", "None"):
            return row[n]
    return None


def salary_text(row: pd.Series) -> str | None:
    lo, hi = _get(row, "min_amount"), _get(row, "max_amount")
    if lo is None and hi is None:
        desc = str(_get(row, "description") or "")
        m = re.search(r"salary[^\n]{0,80}", desc, re.I)
        return m.group(0) if m else None
    cur = _get(row, "currency") or "BDT"
    period = str(_get(row, "interval") or "monthly").capitalize()
    parts = [str(int(float(v))) for v in (lo, hi) if v is not None]
    prefix = "USD" if str(cur).upper() == "USD" else "Tk."
    return f"{prefix} {' - '.join(parts)} ({period})"


def to_schema(raw: pd.DataFrame, snapshot: str) -> pd.DataFrame:
    today = date.today().isoformat()
    rows = []
    for _, r in raw.iterrows():
        sid = re.sub(r"\D", "", str(_get(r, "id") or "")) or str(_get(r, "id") or "")
        url = _get(r, "job_url", "job_url_direct")
        if not sid and url:
            m = re.search(r"(\d{5,})", str(url))
            sid = m.group(1) if m else ""
        title = _get(r, "title")
        company = _get(r, "company")
        desc = _get(r, "description")
        norm = re.sub(r"\W+", " ", f"{title} {company} {str(desc)[:1000]}".lower()).strip()
        rec = {c: None for c in COLUMNS}
        rec.update({
            "Job_ID": f"BDJ_{sid}", "Source_Job_ID": sid, "Source_Website": "bdjobs.com",
            "Original_Job_URL": url, "Collection_Date": today, "Collection_Method": "api_public",
            "Snapshot_ID": snapshot, "Content_Hash": hashlib.md5(norm.encode()).hexdigest(),
            "Job_Title": title, "Company_Name": company,
            "Source_Category": _get(r, "job_function", "company_industry", "category"),
            "Vacancies": _get(r, "vacancy_count", "vacancies"),
            "Location_Raw": _get(r, "location"),
            "Employment_Type": _get(r, "job_type"),
            "Work_Mode": "Remote" if _get(r, "is_remote") in (True, "True") else _get(r, "work_from_home_type"),
            "Experience_Raw": _get(r, "experience_range", "experience", "job_level"),
            "Salary_Raw": salary_text(r),
            "Education_Raw": _get(r, "education", "educational_requirements"),
            "Required_Skills": _get(r, "skills"),
            "Job_Description": desc,
            "Posting_Date": _get(r, "date_posted"),
            "Application_Deadline": _get(r, "deadline", "application_deadline", "expiry_date"),
        })
        rows.append(rec)
    return pd.DataFrame(rows, columns=list(COLUMNS))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pilot", action="store_true", help="collect ~50 postings only")
    ap.add_argument("--max", type=int, default=config.MAX_POSTINGS_PER_RUN)
    ap.add_argument("--snapshot", default=f"{date.today().isocalendar().year}-W{date.today().isocalendar().week:02d}")
    args = ap.parse_args()
    if "YOUR_" in config.USER_AGENT:
        print("Edit USER_AGENT in src/config.py (your GitHub URL + e-mail) before collecting.")
        sys.exit(1)
    max_rows = 50 if args.pilot else args.max
    snapshot = args.snapshot + ("-pilot" if args.pilot else "")
    raw = collect(max_rows, snapshot, args.pilot)
    print("\n[3/3] mapping to schema")
    if raw.empty:
        print("No postings collected. See data/raw/bdjobs/<snapshot>/run_log.json")
        sys.exit(3)
    df = to_schema(raw, snapshot)
    config.INTERIM.mkdir(parents=True, exist_ok=True)
    path = config.INTERIM / f"bdjobs_{snapshot}.csv"
    df.to_csv(path, index=False)
    print(f"Saved {len(df)} postings -> {path.relative_to(config.REPO_ROOT)}")
    print("Fields filled (%):")
    print((df.notna().mean() * 100).round(0).sort_values(ascending=False).to_string())


if __name__ == "__main__":
    main()
