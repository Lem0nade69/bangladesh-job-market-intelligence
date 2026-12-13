"""
Phase 3 - Cleaning pipeline.

Reads every snapshot in data/interim/ (plus hand-recorded rows in data/manual/),
and writes:

  data/processed/jobs_clean.csv     one row per unique posting, all columns (LOCAL ONLY)
  data/processed/jobs_public.csv    same rows, no Job_Description (safe to publish)
  data/processed/job_skills.csv     long table: Job_ID, Skill, Skill_Type, Requirement
  data/processed/observations.csv   Job_ID x Snapshot_ID (for trends across weeks)
  reports/cleaning_report.md        every count and decision, generated from the data

Nothing is silently dropped: each removed or flagged row is counted in the report.

Usage:  python -m src.preprocessing.clean
"""

from __future__ import annotations

import re
from datetime import date

import numpy as np
import pandas as pd

from src import config
from src.collection.schema import COLUMNS, validate
from src.preprocessing import parsers as P
from src.preprocessing.taxonomy import (SKILL_TYPE, classify_industry, extract_disciplines,
                                       extract_skills, standardise_title)

PREFERRED_CUES = re.compile(r"prefer|added advantage|an advantage|is a plus|will be a plus|"
                            r"nice to have|bonus|desirable", re.I)


# ------------------------------------------------------------------- load --
def load_inputs() -> tuple[pd.DataFrame, dict]:
    frames, stats = [], {}
    for path in sorted(config.INTERIM.glob("*.csv")):
        df = pd.read_csv(path, dtype=str)
        stats[path.name] = len(df)
        frames.append(df)
    manual_dir = config.DATA / "manual"
    for path in sorted(manual_dir.glob("*.csv")):
        if path.name == "manual_entry_template.csv":
            continue
        df = pd.read_csv(path, dtype=str)
        df["Collection_Method"] = df["Collection_Method"].fillna("manual")
        stats[f"manual/{path.name}"] = len(df)
        frames.append(df)
    if not frames:
        raise SystemExit("No input files in data/interim/ or data/manual/. Run the collector first.")
    df = pd.concat(frames, ignore_index=True)
    for c in COLUMNS:
        if c not in df.columns:
            df[c] = None
    return df[list(COLUMNS)], stats


# ------------------------------------------------------------- duplicates --
def deduplicate(df: pd.DataFrame, log: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    n0 = len(df)
    df = df.drop_duplicates(subset=["Job_ID", "Snapshot_ID"], keep="last")
    log["exact_repeats_within_snapshot"] = n0 - len(df)

    df["Collection_Date"] = pd.to_datetime(df["Collection_Date"], errors="coerce")
    obs = df[["Job_ID", "Snapshot_ID", "Collection_Date"]].copy()
    seen = obs.groupby("Job_ID")["Collection_Date"].agg(["min", "max", "count"])

    # One analysis row per Job_ID: the most recent version of the ad
    df = df.sort_values("Collection_Date").drop_duplicates("Job_ID", keep="last")
    log["same_ad_in_several_snapshots"] = int((seen["count"] > 1).sum())
    df = df.join(seen.rename(columns={"min": "fs", "max": "ls", "count": "n"}), on="Job_ID")
    df["First_Seen"], df["Last_Seen"], df["Snapshots_Seen"] = df.pop("fs"), df.pop("ls"), df.pop("n")

    # Same text under different IDs -> duplicate advertisement
    df = df.sort_values(["First_Seen", "Job_ID"])
    grp = df.groupby("Content_Hash")["Job_ID"].transform("first")
    df["Duplicate_Group_ID"] = np.where(df.groupby("Content_Hash")["Job_ID"].transform("size") > 1,
                                        "DUP_" + grp.astype(str), None)
    df["Is_Duplicate"] = df.duplicated("Content_Hash", keep="first")
    log["content_duplicates_flagged"] = int(df["Is_Duplicate"].sum())
    return df, obs


# ---------------------------------------------------------------- parsing --
def split_skills(description: str, skills_field: str) -> tuple[list[str], list[str]]:
    desc = description if isinstance(description, str) else ""
    sentences = re.split(r"(?<=[.!?\n•;])\s+", desc)
    pref_text = " ".join(s for s in sentences if PREFERRED_CUES.search(s))
    req_text = " ".join(s for s in sentences if not PREFERRED_CUES.search(s))
    required = set(extract_skills(req_text, skills_field if isinstance(skills_field, str) else ""))
    preferred = set(extract_skills(pref_text)) - required
    return sorted(required), sorted(preferred)


def is_bangla(text) -> bool:
    if not isinstance(text, str) or not text:
        return False
    bn = len(re.findall(r"[ঀ-৿]", text))
    letters = len(re.findall(r"[A-Za-zঀ-৿]", text))
    return letters > 0 and bn / letters > 0.3


def parse_all(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    desc = df["Job_Description"].fillna("")

    # Titles and roles
    std = df["Job_Title"].fillna("").map(standardise_title)
    df["Job_Title_Std"] = std.map(lambda x: x[0])
    df["Is_IT_Role"] = std.map(lambda x: x[1])
    # Unrecognised titles in a skilled-trade category take the category name
    skilled = (df["Job_Title_Std"] == "Other") & (df["Category_Group"] == "Skilled / blue-collar")
    df.loc[skilled, "Job_Title_Std"] = df.loc[skilled, "Source_Category"]

    # Company
    # Some employers append an address ("X (IAHS), USTC Complex, Foy`s Lake ..."): keep the name part
    df["Company_Name"] = (df["Company_Name"].fillna("").str.strip()
                          .str.split(r",| - ", n=1, regex=True).str[0].str.strip(" .").str.strip())
    anon = df["Company_Name"].str.contains(r"confidential|not disclosed|anonymous|^posted by|^$", case=False, regex=True)
    df["Company_Anonymous"] = anon
    df.loc[anon, "Company_Name"] = "Confidential"

    # Industry
    ind = [classify_industry(c if isinstance(c, str) else "", n, t, it)
           for c, n, t, it in zip(df["Source_Category"], df["Company_Name"].where(~anon, ""),
                                  df["Job_Title_Std"], df["Is_IT_Role"])]
    df["Industry"] = [i for i, _ in ind]
    df["Industry_Basis"] = [b for _, b in ind]

    # Location
    loc = df["Location_Raw"].map(P.parse_location).apply(pd.Series)
    df[["Location", "Division", "Is_Overseas"]] = loc[["Location", "Division", "Is_Overseas"]]

    # Employment type & work mode (raw fields first, then description)
    df["Employment_Type"] = [P.parse_employment_type(e, t, d[:3000])
                             for e, t, d in zip(df["Employment_Type"], df["Job_Title"], desc)]
    df["Work_Mode"] = [P.parse_work_mode(w, l, d[:5000])
                       for w, l, d in zip(df["Work_Mode"], df["Location_Raw"], desc)]

    # Experience: use the raw field; fall back to an 'experience' sentence in the description
    def exp_text(raw, d):
        if isinstance(raw, str) and raw.strip():
            return raw
        m = re.search(r"[^.\n]{0,60}(year|fresher)[^.\n]{0,60}experience[^.\n]{0,40}|"
                      r"experience[^.\n]{0,80}(year|fresher)[^.\n]{0,40}", d, re.I)
        return m.group(0) if m else None
    df["Experience_Raw"] = [exp_text(r, d) for r, d in zip(df["Experience_Raw"], desc)]
    exp = df["Experience_Raw"].map(P.parse_experience).apply(pd.Series)
    df[["Minimum_Experience", "Maximum_Experience", "Fresher_Allowed"]] = exp
    df["Fresher_Allowed"] = df["Fresher_Allowed"] | desc.str.contains(P.FRESHER, regex=True)
    df["Experience_Level"] = [P.experience_level(m, t, f) for m, t, f in
                              zip(df["Minimum_Experience"], df["Job_Title"], df["Fresher_Allowed"])]

    # Education: raw field, else the description
    edu_src = df["Education_Raw"].where(df["Education_Raw"].notna() & (df["Education_Raw"] != ""),
                                        desc.str.extract(r"(?is)(education[^\n]{0,300})")[0]
                                        .fillna(desc.str.slice(0, 3000)))
    df["Education_Requirements"] = edu_src.map(P.parse_education).fillna("Not stated")
    df["Fields_Of_Study"] = df["Education_Raw"].map(lambda t: "|".join(extract_disciplines(t)))

    # Salary
    sal = df["Salary_Raw"].map(P.parse_salary).apply(pd.Series)
    for c in sal.columns:
        df[c] = sal[c]
    df["Salary_Monthly_BDT_Min"] = [P.to_monthly_bdt(a, c, p) for a, c, p in
                                    zip(df["Minimum_Salary"], df["Salary_Currency"], df["Salary_Period"])]
    df["Salary_Monthly_BDT_Max"] = [P.to_monthly_bdt(a, c, p) for a, c, p in
                                    zip(df["Maximum_Salary"], df["Salary_Currency"], df["Salary_Period"])]
    df["Salary_Mid_Monthly_BDT"] = df[["Salary_Monthly_BDT_Min", "Salary_Monthly_BDT_Max"]].mean(axis=1)

    # Skills
    req_text = df["Education_Raw"].fillna("")
    sk = [split_skills(f"{t}. {e}. {d}", s) for t, e, d, s in
          zip(df["Job_Title"].fillna(""), req_text, desc, df["Required_Skills"])]
    df["Required_Skills"] = ["|".join(r) for r, _ in sk]
    df["Preferred_Skills"] = ["|".join(p) for _, p in sk]

    # Dates
    for c in ["Posting_Date", "Application_Deadline", "Collection_Date", "First_Seen", "Last_Seen"]:
        df[c] = pd.to_datetime(df[c], errors="coerce").dt.date

    df["Vacancies"] = pd.to_numeric(df["Vacancies"].astype(str).str.extract(r"(\d+)")[0],
                                    errors="coerce").astype("Int64")
    df["Is_Bangla"] = (df["Job_Title"].fillna("") + " " + desc).map(is_bangla)
    df["Has_Requirement_Text"] = (desc.str.len() > 0) | (df["Education_Raw"].fillna("").str.len() > 80)
    return df


# --------------------------------------------------------------- outliers --
def flag_salary_outliers(df: pd.DataFrame, log: dict) -> pd.DataFrame:
    df["Salary_Flag"] = np.where(df["Salary_Disclosed"].astype(bool), "ok", "not_disclosed")
    lo, hi = config.PLAUSIBLE_MONTHLY_BDT
    implaus = df["Salary_Disclosed"].astype(bool) & ~df["Salary_Mid_Monthly_BDT"].between(lo, hi)
    df.loc[implaus, "Salary_Flag"] = "implausible"

    ok = df["Salary_Flag"] == "ok"
    for title, g in df[ok].groupby("Job_Title_Std"):
        if len(g) < 8:      # too few to judge what is unusual
            continue
        q1, q3 = g["Salary_Mid_Monthly_BDT"].quantile([0.25, 0.75])
        iqr = q3 - q1
        df.loc[g.index[g["Salary_Mid_Monthly_BDT"] > q3 + 3 * iqr], "Salary_Flag"] = "high_outlier"
        df.loc[g.index[g["Salary_Mid_Monthly_BDT"] < max(q1 - 3 * iqr, 0)], "Salary_Flag"] = "low_outlier"
    log["salary_flags"] = df["Salary_Flag"].value_counts().to_dict()
    return df


def flag_reposts(df: pd.DataFrame, log: dict) -> pd.DataFrame:
    key = (df["Job_Title"].fillna("").str.lower().str.replace(r"\W+", " ", regex=True).str.strip()
           + "|" + df["Company_Name"].str.lower() + "|" + df["Location"].fillna(""))
    conf = df["Company_Name"] == "Confidential"
    df["Is_Repost_Suspect"] = key.duplicated(keep="first") & ~conf & ~df["Is_Duplicate"]
    log["repost_suspects"] = int(df["Is_Repost_Suspect"].sum())
    return df


# ------------------------------------------------------------------ write --
def df_to_md(t: pd.DataFrame) -> str:
    head = "| " + " | ".join(map(str, t.columns)) + " |"
    sep = "|" + "---|" * len(t.columns)
    body = ["| " + " | ".join(map(str, r)) + " |" for r in t.itertuples(index=False)]
    return "\n".join([head, sep, *body])


def skills_long(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for jid, req, pref in zip(df["Job_ID"], df["Required_Skills"], df["Preferred_Skills"]):
        for kind, s in (("Required", req), ("Preferred", pref)):
            for skill in filter(None, str(s).split("|")):
                rows.append((jid, skill, SKILL_TYPE.get(skill, "other"), kind))
    return pd.DataFrame(rows, columns=["Job_ID", "Skill", "Skill_Type", "Requirement"])


def missing_table(df: pd.DataFrame) -> pd.DataFrame:
    cols = ["Company_Name", "Source_Category", "Location_Raw", "Employment_Type", "Work_Mode",
            "Experience_Raw", "Salary_Raw", "Education_Raw", "Job_Description", "Posting_Date",
            "Application_Deadline", "Vacancies"]
    out = []
    for c in cols:
        s = df[c]
        empty = s.isna() | s.astype(str).str.strip().isin(["", "None", "nan", "Not stated"])
        out.append((c, int(empty.sum()), round(100 * empty.mean(), 1)))
    return pd.DataFrame(out, columns=["Field", "Missing", "Missing_%"])


def write_report(df, raw_missing, stats, log, problems) -> None:
    n = len(df)
    def pct(x): return f"{x} ({100 * x / n:.1f}%)" if n else str(x)
    lines = [
        "# Cleaning report", f"_Generated {date.today().isoformat()} by `src/preprocessing/clean.py`._", "",
        "## Inputs", *[f"- `{k}`: {v} rows" for k, v in stats.items()], "",
        "## Duplicates",
        f"- Exact repeats of the same ad within one snapshot removed: {log['exact_repeats_within_snapshot']}",
        f"- Ads seen in more than one snapshot (kept once, `Snapshots_Seen` > 1): {log['same_ad_in_several_snapshots']}",
        f"- **Unique postings after de-duplication: {n}**",
        f"- Same text under a different ID (`Is_Duplicate`, excluded from counts): {pct(log['content_duplicates_flagged'])}",
        f"- Likely reposts (same title + company + location, `Is_Repost_Suspect`): {pct(log['repost_suspects'])}", "",
        "## Missing values in source fields (before parsing)", df_to_md(raw_missing), "",
        "## Salary",
        f"- Disclosed: {pct(int(df['Salary_Disclosed'].astype(bool).sum()))}",
        *[f"- `{k}`: {v}" for k, v in log["salary_flags"].items()],
        "- Salary statistics use only rows with `Salary_Flag == 'ok'`. Not-disclosed salaries are never imputed.",
        f"- USD converted at {config.USD_TO_BDT} BDT (Bangladesh Bank, 08-Nov-2026); yearly ÷ 12; hourly × {config.WORK_HOURS_PER_MONTH}.", "",
        "## Classification coverage",
        f"- Job_Title_Std = 'Other': {pct(int((df['Job_Title_Std'] == 'Other').sum()))}",
        f"- Industry = 'Unclassified': {pct(int((df['Industry'] == 'Unclassified').sum()))}",
        "- Industry decided by: " + ", ".join(f"{k} {v}" for k, v in df["Industry_Basis"].value_counts().items()),
        f"- Experience_Level = 'Not stated': {pct(int((df['Experience_Level'] == 'Not stated').sum()))}",
        f"- Location unclear: {pct(int((df['Location'] == 'Other / unclear').sum()))}",
        f"- Mostly-Bangla postings (skills under-detected): {pct(int(df['Is_Bangla'].sum()))}",
        f"- Postings with zero skills detected: {pct(int((df['Required_Skills'] == '').sum()))}", "",
        "## Schema validation", *([f"- ⚠ {p}" for p in problems] or ["- Passed"]), "",
        "## Decisions",
        "- One analysis row per BDJobs ID; the latest snapshot's version wins (deadlines/salaries can be edited).",
        "- Confidential employers count toward totals but not toward company rankings.",
        "- Experience level is decided by minimum years (0–1 Entry, 2–4 Mid, 5+ Senior); title words only when years are missing.",
        "- Education = the lowest qualification mentioned (the minimum needed to apply).",
        "- Salary outliers: implausible values (outside 3,000–2,000,000 BDT/month) are parsing errors; "
        "3×IQR outliers within a job family (n ≥ 8) are kept but flagged.",
    ]
    config.REPORTS.mkdir(exist_ok=True)
    (config.REPORTS / "cleaning_report.md").write_text("\n".join(lines), encoding="utf-8")


def run() -> pd.DataFrame:
    df, stats = load_inputs()
    log: dict = {}
    df, obs = deduplicate(df, log)
    raw_missing = missing_table(df)
    df = parse_all(df)
    df = flag_salary_outliers(df, log)
    df = flag_reposts(df, log)
    problems = [p for p in validate(df) if "repeated" not in p]

    config.PROCESSED.mkdir(parents=True, exist_ok=True)
    df.to_csv(config.PROCESSED / "jobs_clean.csv", index=False)
    df.drop(columns=["Job_Description"]).to_csv(config.PROCESSED / "jobs_public.csv", index=False)
    skills_long(df).to_csv(config.PROCESSED / "job_skills.csv", index=False)
    obs.to_csv(config.PROCESSED / "observations.csv", index=False)
    write_report(df, raw_missing, stats, log, problems)
    print(f"Clean postings: {len(df)}  (see reports/cleaning_report.md)")
    return df


if __name__ == "__main__":
    run()
