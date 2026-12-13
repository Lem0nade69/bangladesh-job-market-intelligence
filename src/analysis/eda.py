"""
Phase 4 - Exploratory analysis: charts + computed summary.

Reads data/processed/ and writes
  visuals/NN_<name>.png                 1600x1000 px charts (LinkedIn-ready)
  reports/eda_summary.json               every number the charts show
  reports/findings.md                    findings draft written FROM those numbers

Rules this module follows
  * Duplicate ads (Is_Duplicate) are excluded from every count.
  * Every chart states its sample size; salary charts use Salary_Flag == 'ok' only.
  * A group with fewer than MIN_SALARY_N disclosed salaries gets no salary statistic.

Usage:  python -m src.analysis.eda
"""

from __future__ import annotations

import json
from datetime import date
from itertools import combinations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from src import config  # noqa: E402
from src.preprocessing.taxonomy import LANGUAGES  # noqa: E402

MIN_SALARY_N = 10
SOURCE_NOTE = "BDJobs listings live on 15 Jun 2026 (Cleaned_BDJobs dataset), de-duplicated"
BLUE, ORANGE, INK, INK2, GRID, AXIS = "#257de0", "#f47230", "#191919", "#666666", "#e7e7e7", "#c2c2c2"
SEQ = LinearSegmentedColormap.from_list("seq", ["#f4f8fe", "#9dc8f7", "#338ced", "#1757ac", "#0e3d7e"])
DATA_FAMILIES = ["Data Analyst", "Data Scientist", "Data Engineer", "Business Intelligence"]
IT_COMPARE = DATA_FAMILIES + ["Software Engineer", "Backend Developer", "Frontend Developer",
                              "Full Stack Developer", "Mobile Developer", "QA / Test Engineer",
                              "DevOps / Cloud Engineer", "Network / System Admin", "IT Support"]

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 12, "axes.edgecolor": AXIS,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.facecolor": "white", "axes.facecolor": "white",
})

summary: dict = {}


# ---------------------------------------------------------------- helpers --
def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    jobs = pd.read_csv(config.PROCESSED / "jobs_public.csv", low_memory=False)
    skills = pd.read_csv(config.PROCESSED / "job_skills.csv")
    for c in ["Is_Duplicate", "Salary_Disclosed", "Is_IT_Role", "Fresher_Allowed",
              "Company_Anonymous", "Is_Overseas", "Has_Requirement_Text"]:
        if c not in jobs.columns:
            jobs[c] = False
        jobs[c] = jobs[c].astype(str).str.lower().eq("true")
    jobs = jobs[~jobs["Is_Duplicate"]].copy()
    skills = skills[skills["Job_ID"].isin(jobs["Job_ID"])]
    return jobs, skills


def finish(fig, ax, title: str, subtitle: str, name: str, n_label: str) -> None:
    fig.suptitle(title, x=0.02, y=0.982, ha="left", fontsize=19, fontweight="bold", color=INK)
    ax.set_title(subtitle, loc="left", fontsize=12.5, color=INK2, pad=12)
    fig.text(0.02, 0.015, f"Source: {SOURCE_NOTE} · {n_label} · Thamim Khan",
             fontsize=9.5, color=INK2)
    fig.tight_layout(rect=(0, 0.035, 1, 0.955))
    config.VISUALS.mkdir(exist_ok=True)
    fig.savefig(config.VISUALS / f"{name}.png", dpi=100)
    plt.close(fig)


def hbar(series: pd.Series, title: str, subtitle: str, name: str, n_label: str,
         fmt=lambda v: f"{v:,.0f}", highlight: set | None = None, xlabel: str = "Job postings") -> None:
    s = series.sort_values()
    fig, ax = plt.subplots(figsize=(16, 10))
    colors = [ORANGE if highlight and i in highlight else BLUE for i in s.index]
    bars = ax.barh(s.index.astype(str), s.values, color=colors, height=0.68)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(xlabel)
    for b, v in zip(bars, s.values):
        ax.text(b.get_width() + s.max() * 0.008, b.get_y() + b.get_height() / 2, fmt(v),
                va="center", fontsize=11, color=INK)
    ax.set_xlim(0, s.max() * 1.12)
    finish(fig, ax, title, subtitle, name, n_label)


def pct(part, whole) -> float:
    return round(100 * part / whole, 1) if whole else 0.0


# ------------------------------------------------------------------ charts --
def c01_industry(jobs):
    s = jobs["Industry"].value_counts()
    known = s.drop("Unclassified", errors="ignore")
    top = known.head(12)
    summary["industry"] = {"n": len(jobs), "counts": s.to_dict(),
                           "unclassified_pct": pct(s.get("Unclassified", 0), len(jobs))}
    lead, lead_share = top.index[0], pct(top.iloc[0], len(jobs))
    hbar(top, f"{lead} posts the most jobs ({lead_share}% of postings)",
         f"Industry inferred from employer name or category, top 12 · {summary['industry']['unclassified_pct']}% could not be classified",
         "01_jobs_by_industry", f"n = {len(jobs):,} postings")


def c02_tech_skills(jobs, skills):
    tech = skills[~skills["Skill_Type"].isin(["soft"])].drop_duplicates(["Job_ID", "Skill"])
    with_any = tech["Job_ID"].nunique()
    s = tech["Skill"].value_counts().head(20)
    if s.empty:
        return
    summary["tech_skills"] = {"postings_with_any_tech_skill": int(with_any),
                              "pct_postings_with_requirement_text": pct(jobs["Has_Requirement_Text"].sum(), len(jobs)),
                              "counts": s.to_dict()}
    hbar(s, f"{s.index[0]} is the most-named technical skill",
         f"Postings naming each skill in the title, requirements or description · only {with_any:,} of "
         f"{len(jobs):,} ads name any technical skill, so treat these as lower bounds",
         "02_top_technical_skills", f"n = {len(jobs):,} postings")


def c02b_fields_of_study(jobs):
    f = jobs["Fields_Of_Study"].fillna("").str.split("|").explode()
    f = f[f != ""]
    s = f.value_counts()
    named = jobs["Fields_Of_Study"].fillna("").ne("").sum()
    summary["fields_of_study"] = {"postings_naming_a_field": int(named),
                                  "pct": pct(named, len(jobs)), "counts": s.to_dict()}
    if s.empty:
        return
    hbar(s.head(15), f"{s.index[0]} is the most requested field of study",
         f"Postings naming each discipline in the education requirement · {pct(named, len(jobs))}% of ads name one",
         "02b_fields_of_study", f"n = {named:,} postings naming a field")


def c01b_category(jobs):
    s = jobs["Source_Category"].value_counts()
    grp = jobs.groupby("Source_Category")["Category_Group"].first()
    summary["category"] = {"counts": s.to_dict(),
                           "group_pct": (jobs["Category_Group"].value_counts() / len(jobs) * 100).round(1).to_dict()}
    top = s.head(15)
    skilled = {c for c in top.index if grp.get(c) == "Skilled / blue-collar"}
    hbar(top, f"{top.index[0]} is the largest BDJobs category ({pct(top.iloc[0], len(jobs))}% of ads)",
         "Postings by BDJobs job category (job function), top 15"
         + (" · skilled-trade categories in orange" if skilled else ""),
         "01b_jobs_by_category", f"n = {len(jobs):,} postings", highlight=skilled)


def c03_languages(jobs, skills):
    it = jobs[jobs["Is_IT_Role"]]
    lang = skills[skills["Skill"].isin(LANGUAGES) & skills["Job_ID"].isin(it["Job_ID"])]
    s = lang.drop_duplicates(["Job_ID", "Skill"])["Skill"].value_counts()
    summary["languages_in_it_postings"] = {"n_it": len(it), "counts": s.to_dict()}
    if s.empty or s.iloc[0] < 10:
        summary["languages_chart"] = (f"skipped: only {lang['Job_ID'].nunique()} of {len(it)} IT ads name a "
                                      "programming language (top language < 10 mentions)")
        return
    hbar(s, f"{s.index[0]} is the most-named programming language in IT ads",
         f"IT/data postings naming each language · {lang['Job_ID'].nunique()} of {len(it)} IT ads name one",
         "03_programming_languages", f"n = {len(it):,} IT/data postings")


def salary_rows(jobs):
    return jobs[jobs["Salary_Flag"] == "ok"].copy()


def c04_salary_dist(jobs):
    sal = salary_rows(jobs)
    summary["salary"] = {"disclosed_pct": pct(jobs["Salary_Disclosed"].sum(), len(jobs)),
                         "n_usable": len(sal)}
    if len(sal) < MIN_SALARY_N:
        return
    v = sal["Salary_Mid_Monthly_BDT"]
    med = v.median()
    summary["salary"].update(median=float(med), p25=float(v.quantile(.25)), p75=float(v.quantile(.75)))
    fig, ax = plt.subplots(figsize=(16, 10))
    cap = v.quantile(0.98)
    ax.hist(v.clip(upper=cap), bins=40, color=BLUE, edgecolor="white", linewidth=2)
    ax.axvline(med, color=INK, lw=2, ls="--")
    ax.text(med, ax.get_ylim()[1] * 0.95, f"  median Tk {med:,.0f}", color=INK, fontsize=12)
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("Advertised monthly salary, midpoint of range (BDT; top 2% shown at the cap)")
    ax.set_ylabel("Postings")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x/1000:,.0f}k"))
    finish(fig, ax, f"Half of advertised salaries are below Tk {med:,.0f} a month",
           f"Only {summary['salary']['disclosed_pct']}% of postings disclose a salary - this chart covers those",
           "04_salary_distribution", f"n = {len(sal):,} postings with a usable salary")


def c05_salary_by_exp(jobs):
    sal = salary_rows(jobs)
    order = [l for l in ["Entry", "Mid", "Senior"] if (sal["Experience_Level"] == l).sum() >= MIN_SALARY_N]
    if len(order) < 2:
        return
    data = [sal.loc[sal["Experience_Level"] == l, "Salary_Mid_Monthly_BDT"] for l in order]
    meds = {l: float(d.median()) for l, d in zip(order, data)}
    summary["salary_by_level_median"] = {l: {"median": meds[l], "n": int(len(d))} for l, d in zip(order, data)}
    fig, ax = plt.subplots(figsize=(16, 10))
    bp = ax.boxplot(data, orientation="horizontal", widths=0.5, patch_artist=True, showfliers=False,
                    medianprops={"color": INK, "lw": 2.5})
    for p in bp["boxes"]:
        p.set(facecolor="#9dc8f7", edgecolor=BLUE, lw=1.5)
    ax.set_yticks(range(1, len(order) + 1), [f"{l}\n(n={len(d)})" for l, d in zip(order, data)])
    for i, l in enumerate(order, 1):
        ax.text(meds[l], i + 0.32, f"Tk {meds[l]:,.0f}", ha="center", fontsize=12, color=INK)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"{x/1000:,.0f}k"))
    ax.set_xlabel("Advertised monthly salary, midpoint (BDT) · box = middle 50%, line = median")
    ax.grid(axis="y", visible=False)
    title = "Median advertised salary: " + " · ".join(f"{l} Tk {meds[l]/1000:,.0f}k" for l in order)
    finish(fig, ax, title,
           "Advertised salary by experience level (Entry 0-1 yrs, Mid 2-4, Senior 5+)",
           "05_salary_by_experience", f"n = {sum(len(d) for d in data):,} postings with salary")


def c06_location(jobs):
    bd = jobs[~jobs["Is_Overseas"]]
    s = bd["Division"].fillna("Not stated").value_counts()
    summary["division"] = s.to_dict()
    summary["district_top10"] = bd["Location"].value_counts().head(10).to_dict()
    lead = s.index[0]
    hbar(s, f"{lead} division accounts for {pct(s.iloc[0], len(bd))}% of postings",
         "Job postings by division ('Multiple' = several divisions or anywhere in Bangladesh)",
         "06_jobs_by_location", f"n = {len(bd):,} postings in Bangladesh")


def c07_companies(jobs):
    named = jobs[~jobs["Company_Anonymous"]]
    s = named["Company_Name"].value_counts().head(15)
    summary["companies"] = {"distinct": int(named["Company_Name"].nunique()),
                            "confidential_pct": pct(jobs["Company_Anonymous"].sum(), len(jobs)),
                            "top15": s.to_dict()}
    hbar(s, f"{s.index[0]} has the most open postings",
         f"Postings per employer, top 15 · {summary['companies']['confidential_pct']}% of ads hide the employer",
         "07_top_hiring_companies", f"n = {len(named):,} postings with a named employer")


def c08_work_mode(jobs):
    s = jobs["Work_Mode"].value_counts()
    summary["work_mode_pct"] = (s / len(jobs) * 100).round(1).to_dict()
    stated = s.drop("Not stated", errors="ignore")
    remote = pct(s.get("Remote", 0) + s.get("Hybrid", 0), len(jobs))
    hbar(s, f"Only {remote}% of postings offer remote or hybrid work",
         f"Work arrangement as stated in the ad · {summary['work_mode_pct'].get('Not stated', 0)}% do not say "
         "(most of those are likely on-site)", "08_work_mode", f"n = {len(jobs):,} postings",
         highlight={"Remote", "Hybrid"})


def c09_education(jobs):
    order = ["SSC", "HSC", "Diploma", "Bachelors", "Masters", "PhD", "Other / not specific", "Not stated"]
    s = jobs["Education_Requirements"].value_counts().reindex(order).dropna()
    summary["education_pct"] = (s / len(jobs) * 100).round(1).to_dict()
    fig, ax = plt.subplots(figsize=(16, 10))
    bars = ax.bar(s.index, s.values, color=BLUE, width=0.62)
    for b, v in zip(bars, s.values):
        ax.text(b.get_x() + b.get_width() / 2, v + s.max() * 0.01, f"{pct(v, len(jobs))}%",
                ha="center", fontsize=12, color=INK)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Job postings")
    known = s.drop(["Not stated", "Other / not specific"], errors="ignore")
    title = (f"{known.idxmax()} is the most common minimum qualification" if not known.empty
             else "Most postings do not state a minimum qualification")
    finish(fig, ax, title,
           "Lowest qualification an applicant needs, as stated in the posting",
           "09_education_requirements", f"n = {len(jobs):,} postings")


def c10_entry_level(jobs, skills):
    entry = jobs[(jobs["Experience_Level"] == "Entry") | jobs["Fresher_Allowed"]]
    summary["entry"] = {"n": len(entry), "pct": pct(len(entry), len(jobs))}
    by_ind = (entry["Industry"].value_counts() / jobs["Industry"].value_counts() * 100)
    counts = jobs["Industry"].value_counts()
    by_ind = by_ind[counts[by_ind.index] >= 50].drop("Unclassified", errors="ignore").dropna().round(1)
    summary["entry"]["share_by_industry"] = by_ind.sort_values(ascending=False).to_dict()
    sk = skills[skills["Job_ID"].isin(entry["Job_ID"])].drop_duplicates(["Job_ID", "Skill"])
    summary["entry"]["top_skills_pct"] = (sk["Skill"].value_counts().head(10) / max(len(entry), 1) * 100).round(1).to_dict()
    summary["entry"]["education_pct"] = (entry["Education_Requirements"].value_counts() / len(entry) * 100).round(1).to_dict()
    f = entry["Fields_Of_Study"].fillna("").str.split("|").explode()
    summary["entry"]["fields_of_study"] = f[f != ""].value_counts().head(8).to_dict()
    summary["entry"]["top_titles"] = entry["Job_Title_Std"].value_counts().head(8).to_dict()
    summary["entry"]["salary_disclosed_pct"] = pct(entry["Salary_Disclosed"].sum(), len(entry))
    if by_ind.empty:
        return
    hbar(by_ind.sort_values().tail(12), f"{summary['entry']['pct']}% of postings are open to fresh graduates",
         "Share of each industry's postings that are entry-level or accept freshers (industries with 50+ postings)",
         "10_entry_level_opportunities", f"n = {len(entry):,} entry-level postings",
         fmt=lambda v: f"{v:.0f}%", xlabel="% of the industry's postings")


def c11_it_roles(jobs, skills):
    it = jobs[jobs["Job_Title_Std"].isin(IT_COMPARE)]
    s = it["Job_Title_Std"].value_counts()
    summary["it_role_counts"] = s.to_dict()
    if s.empty:
        return
    hbar(s, f"{s.index[0]} roles dominate IT hiring",
         "IT and data postings by role family · data roles highlighted",
         "11_data_and_it_role_demand", f"n = {len(it):,} IT/data postings",
         highlight=set(DATA_FAMILIES))

    # Skill profile heatmap: % of each role's postings that mention a skill
    roles = [r for r in ["Data Analyst", "Data Scientist", "Data Engineer", "Business Intelligence",
                         "Software Engineer", "Backend Developer", "Frontend Developer"] if s.get(r, 0) >= 20]
    if len(roles) < 2:
        summary["role_skill_matrix"] = "skipped: fewer than 2 IT roles with 20+ postings"
        return
    sk = skills.merge(jobs[["Job_ID", "Job_Title_Std"]], on="Job_ID")
    sk = sk[sk["Job_Title_Std"].isin(roles) & (sk["Skill_Type"] != "soft")].drop_duplicates(["Job_ID", "Skill"])
    mat = pd.crosstab(sk["Skill"], sk["Job_Title_Std"]).reindex(columns=roles, fill_value=0)
    mat = (mat / s[roles] * 100).round(0)
    mat = mat.loc[mat.max(axis=1).sort_values(ascending=False).index[:15]]
    if mat.empty or mat.values.max() < 20:
        summary["role_skill_matrix"] = "skipped: no skill reaches 20% of any role's postings (too little skill text)"
        return
    summary["role_skill_matrix_pct"] = mat.to_dict()
    fig, ax = plt.subplots(figsize=(16, 10))
    im = ax.imshow(mat.values, cmap=SEQ, aspect="auto", vmin=0, vmax=100)
    ax.set_xticks(range(len(roles)), [f"{r}\n(n={s[r]})" for r in roles], fontsize=11)
    ax.set_yticks(range(len(mat)), mat.index)
    ax.grid(False)
    for (i, j), v in np.ndenumerate(mat.values):
        ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=10.5,
                color="white" if v >= 55 else INK)
    cb = fig.colorbar(im, ax=ax, fraction=0.025)
    cb.set_label("% of the role's postings")
    finish(fig, ax, "Data and software roles ask for different toolkits",
           "% of postings in each role that mention the skill, top 15 technical skills",
           "11b_role_skill_profiles", f"n = {int(s[roles].sum()):,} postings")


def c12_cooccurrence(jobs, skills):
    tech = skills[skills["Skill_Type"] != "soft"].drop_duplicates(["Job_ID", "Skill"])
    top = tech["Skill"].value_counts().head(15).index.tolist()
    if len(top) < 4:
        return
    sets = tech[tech["Skill"].isin(top)].groupby("Job_ID")["Skill"].apply(set)
    m = pd.DataFrame(0, index=top, columns=top)
    pairs = {}
    for ss in sets:
        for a, b in combinations(sorted(ss), 2):
            m.loc[a, b] += 1
            m.loc[b, a] += 1
            pairs[f"{a} + {b}"] = pairs.get(f"{a} + {b}", 0) + 1
    summary["top_skill_pairs"] = dict(sorted(pairs.items(), key=lambda x: -x[1])[:10])
    multi = int((sets.map(len) >= 2).sum())
    if not pairs or max(pairs.values()) < 10:
        summary["skill_cooccurrence"] = (f"skipped: only {multi} postings name 2+ of the top skills; "
                                         "no pair appears 10+ times")
        return
    mask = np.triu(np.ones_like(m, dtype=bool))
    vals = np.where(mask, np.nan, m.values)
    fig, ax = plt.subplots(figsize=(16, 10))
    im = ax.imshow(vals, cmap=SEQ, aspect="auto")
    ax.set_xticks(range(len(top)), top, rotation=45, ha="right")
    ax.set_yticks(range(len(top)), top)
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    vmax = np.nanmax(vals) if np.isfinite(np.nanmax(vals)) else 1
    for (i, j), v in np.ndenumerate(vals):
        if not np.isnan(v) and v > 0:
            ax.text(j, i, f"{int(v)}", ha="center", va="center", fontsize=9.5,
                    color="white" if v > vmax * 0.55 else INK)
    fig.colorbar(im, ax=ax, fraction=0.025).set_label("Postings mentioning both")
    best = next(iter(summary["top_skill_pairs"]), "")
    finish(fig, ax, f"{best} is the most common skill pairing",
           "Number of postings that mention both skills, top 15 technical skills",
           "12_skill_cooccurrence", f"n = {multi:,} postings with 2+ of these skills")


# ---------------------------------------------------------------- findings --
def write_findings(jobs) -> None:
    S = summary
    L = [f"# Key findings", f"_Auto-drafted {date.today().isoformat()} from `reports/eda_summary.json`. "
         "Edit the wording, but every number here comes from the data._", "",
         f"**Dataset:** {len(jobs):,} unique postings · {jobs['Snapshot_ID'].nunique()} snapshot(s) · "
         f"listings live on {jobs['Collection_Date'].max()} · source: secondary dataset Cleaned_BDJobs.csv "
         f"(231,112 rows → {len(jobs):,} unique postings after removing repeats)", ""]
    ind = {k: v for k, v in S["industry"]["counts"].items() if k != "Unclassified"}
    if ind:
        k1 = list(ind)[:3]
        L.append(f"1. **Industries:** {', '.join(f'{k} ({pct(ind[k], len(jobs))}%)' for k in k1)} lead postings.")
    if S.get("category"):
        c = list(S["category"]["counts"].items())[:3]
        L.append("   **BDJobs categories:** " + ", ".join(f"{k} ({pct(v, len(jobs))}%)" for k, v in c)
                 + f"; skilled/blue-collar categories are {S['category']['group_pct'].get('Skilled / blue-collar', 0)}% of ads.")
    if S.get("tech_skills"):
        t = list(S["tech_skills"]["counts"].items())[:5]
        L.append(f"2. **Skills:** only {S['tech_skills']['postings_with_any_tech_skill']:,} ads name a technical skill; "
                 "most named: " + ", ".join(f"{k} ({v})" for k, v in t) + ".")
    if S.get("fields_of_study", {}).get("counts"):
        f = list(S["fields_of_study"]["counts"].items())[:5]
        L.append(f"   **Fields of study** ({S['fields_of_study']['pct']}% of ads name one): "
                 + ", ".join(f"{k} ({v})" for k, v in f) + ".")
    if S.get("languages_in_it_postings", {}).get("counts"):
        l = list(S["languages_in_it_postings"]["counts"].items())[:4]
        L.append(f"3. **Languages ({S['languages_in_it_postings']['n_it']} IT postings):** "
                 + ", ".join(f"{k} {v}" for k, v in l) + ".")
    sal = S.get("salary", {})
    if "median" in sal:
        L.append(f"4. **Salary:** only {sal['disclosed_pct']}% of ads disclose pay. Among those, the median "
                 f"advertised midpoint is Tk {sal['median']:,.0f}/month (middle half: Tk {sal['p25']:,.0f}–{sal['p75']:,.0f}).")
    else:
        L.append(f"4. **Salary:** only {sal.get('disclosed_pct', 0)}% of ads disclose pay - too few for reliable statistics.")
    if S.get("salary_by_level_median"):
        L.append("5. **By level:** " + ", ".join(f"{k} Tk {v['median']:,.0f} (n={v['n']})"
                                            for k, v in S["salary_by_level_median"].items()) + ".")
    if S.get("companies"):
        c = list(S["companies"]["top15"].items())[:3]
        L.append(f"6. **Employers:** {S['companies']['distinct']:,} named employers; top posters: "
                 + ", ".join(f"{k} ({v})" for k, v in c) + f". {S['companies']['confidential_pct']}% of ads are confidential.")
    w = S.get("work_mode_pct", {})
    L.append(f"7. **Work mode:** Remote {w.get('Remote', 0)}%, Hybrid {w.get('Hybrid', 0)}%, "
             f"On-site stated {w.get('On-site', 0)}%, not stated {w.get('Not stated', 0)}%.")
    e = S.get("education_pct", {})
    if e:
        L.append("8. **Education:** " + ", ".join(f"{k} {v}%" for k, v in e.items()) + ".")
    en = S.get("entry", {})
    if en:
        ed = en.get("education_pct", {})
        fs = list(en.get("fields_of_study", {}).items())[:4]
        tt = list(en.get("top_titles", {}).items())[:4]
        L.append(f"9. **Fresh graduates:** {en['pct']}% of postings ({en['n']:,}) are entry-level or accept freshers. "
                 f"{ed.get('Bachelors', 0)}% of them ask for a bachelor's, {ed.get('HSC', 0) + ed.get('SSC', 0):.1f}% only SSC/HSC; "
                 "most-requested fields: " + ", ".join(f"{k} ({v})" for k, v in fs)
                 + "; commonest roles: " + ", ".join(f"{k} ({v})" for k, v in tt) + ".")
    skipped = [v for k, v in S.items() if isinstance(v, str) and v.startswith("skipped")]
    if skipped:
        L.append("   **Not charted (too little evidence):** " + "; ".join(skipped) + ".")
    if S.get("it_role_counts"):
        L.append("10. **IT roles:** " + ", ".join(f"{k} {v}" for k, v in list(S["it_role_counts"].items())[:6]) + ".")
    L += ["", "See `reports/limitations.md` before quoting any number."]
    (config.REPORTS / "findings_auto.md").write_text("\n".join(L), encoding="utf-8")


def run() -> None:
    config.VISUALS.mkdir(exist_ok=True)
    for old in config.VISUALS.glob("*.png"):   # never leave charts from an earlier dataset
        old.unlink()
    jobs, skills = load()
    summary["n_postings"] = len(jobs)
    for fn in (c01_industry, c01b_category, c02b_fields_of_study, c04_salary_dist, c05_salary_by_exp, c06_location, c07_companies,
               c08_work_mode, c09_education):
        fn(jobs)
    for fn in (c02_tech_skills, c03_languages, c10_entry_level, c11_it_roles, c12_cooccurrence):
        fn(jobs, skills)
    (config.REPORTS / "eda_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    write_findings(jobs)
    print(f"Charts -> visuals/, numbers -> reports/eda_summary.json, draft -> reports/findings_auto.md")


if __name__ == "__main__":
    run()
