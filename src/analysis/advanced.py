"""
Phase 7 (optional) - Advanced analysis. Run only after the core EDA is done.

1. TF-IDF: the words that most distinguish each IT role family's descriptions.
2. Clustering: group postings by description text (TF-IDF + KMeans) and check
   how well clusters line up with our rule-based title families. This VALIDATES
   the title rules; it does not replace them.
3. Data Analyst vs Data Scientist skill gap (share of postings, difference).
4. Skill salary association: median advertised salary with vs without a skill,
   with n and a bootstrap 90% interval. Association, not causation.

Needs the LOCAL jobs_clean.csv (descriptions). Outputs:
  reports/advanced_summary.json, visuals/13_*.png, visuals/14_*.png

Usage:  python -m src.analysis.advanced
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src import config  # noqa: E402
from src.analysis.eda import BLUE, INK, ORANGE, finish  # noqa: E402

out: dict = {}


def load():
    jobs = pd.read_csv(config.PROCESSED / "jobs_clean.csv", low_memory=False)
    for c in ["Is_Duplicate", "Is_IT_Role"]:
        jobs[c] = jobs[c].astype(str).str.lower().eq("true")
    jobs = jobs[~jobs["Is_Duplicate"]]
    skills = pd.read_csv(config.PROCESSED / "job_skills.csv")
    return jobs, skills[skills["Job_ID"].isin(jobs["Job_ID"])]


def tfidf_terms(jobs: pd.DataFrame, min_docs: int = 15) -> None:
    from sklearn.feature_extraction.text import TfidfVectorizer
    it = jobs[jobs["Is_IT_Role"] & jobs["Job_Description"].notna()]
    fams = it["Job_Title_Std"].value_counts()
    fams = fams[fams >= min_docs].index
    if len(fams) < 2:
        out["tfidf"] = "skipped: fewer than 2 IT families with enough postings"
        return
    docs = it[it["Job_Title_Std"].isin(fams)].groupby("Job_Title_Std")["Job_Description"].apply(" ".join)
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1, max_df=0.8,
                          token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z+#.]{1,}\b")
    X = vec.fit_transform(docs.values)
    terms = np.array(vec.get_feature_names_out())
    out["tfidf_top_terms"] = {fam: terms[np.argsort(X[i].toarray()[0])[::-1][:12]].tolist()
                              for i, fam in enumerate(docs.index)}


def cluster_roles(jobs: pd.DataFrame, k: int = 8) -> None:
    from sklearn.cluster import KMeans
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics import adjusted_rand_score
    d = jobs[jobs["Job_Description"].notna()].copy()
    if len(d) < 100:
        out["clusters"] = "skipped: fewer than 100 postings with descriptions"
        return
    vec = TfidfVectorizer(stop_words="english", max_features=3000, min_df=3, max_df=0.6)
    X = vec.fit_transform(d["Job_Title"].fillna("") + " " + d["Job_Description"])
    km = KMeans(n_clusters=k, n_init=10, random_state=42).fit(X)
    d["cluster"] = km.labels_
    terms = np.array(vec.get_feature_names_out())
    summary = {}
    for c in range(k):
        top_terms = terms[np.argsort(km.cluster_centers_[c])[::-1][:8]].tolist()
        fam = d.loc[d["cluster"] == c, "Job_Title_Std"].value_counts()
        summary[f"cluster_{c}"] = {"size": int((d["cluster"] == c).sum()), "top_terms": top_terms,
                                   "main_title_family": fam.index[0],
                                   "purity_pct": round(100 * fam.iloc[0] / fam.sum(), 1)}
    out["clusters"] = summary
    out["cluster_vs_title_rules_ARI"] = round(adjusted_rand_score(d["Job_Title_Std"], d["cluster"]), 3)


def da_vs_ds(jobs, skills) -> None:
    fam = jobs.set_index("Job_ID")["Job_Title_Std"]
    s = skills.assign(fam=skills["Job_ID"].map(fam)).query("fam in ['Data Analyst', 'Data Scientist']")
    n = jobs["Job_Title_Std"].value_counts()
    if n.get("Data Analyst", 0) < 10 or n.get("Data Scientist", 0) < 10:
        out["da_vs_ds"] = f"skipped: n DA={n.get('Data Analyst', 0)}, DS={n.get('Data Scientist', 0)} (need 10+ each)"
        return
    s = s[s["Skill_Type"] != "soft"].drop_duplicates(["Job_ID", "Skill"])
    tab = pd.crosstab(s["Skill"], s["fam"])
    tab = tab.div([n["Data Analyst"], n["Data Scientist"]], axis=1) * 100
    tab = tab.loc[tab.max(axis=1).sort_values(ascending=False).index[:14]].sort_values("Data Analyst")
    out["da_vs_ds_pct"] = tab.round(1).to_dict()
    fig, ax = plt.subplots(figsize=(16, 10))
    y = np.arange(len(tab))
    ax.hlines(y, tab["Data Analyst"], tab["Data Scientist"], color="#c2c2c2", lw=2)
    ax.scatter(tab["Data Analyst"], y, s=110, color=BLUE, label=f"Data Analyst (n={n['Data Analyst']})", zorder=3)
    ax.scatter(tab["Data Scientist"], y, s=110, color=ORANGE, label=f"Data Scientist (n={n['Data Scientist']})", zorder=3)
    ax.set_yticks(y, tab.index)
    ax.set_xlabel("% of the role's postings mentioning the skill")
    ax.legend(loc="lower right", frameon=False)
    ax.grid(axis="y", visible=False)
    finish(fig, ax, "Data Analyst vs Data Scientist: where the skill asks differ",
           "Share of postings mentioning each skill, top 14 technical skills",
           "13_data_analyst_vs_data_scientist",
           f"n = {n['Data Analyst'] + n['Data Scientist']} postings")


def skill_salary(jobs, skills, min_n: int = 15, boots: int = 500) -> None:
    sal = jobs[(jobs["Salary_Flag"] == "ok") & jobs["Is_IT_Role"]][["Job_ID", "Salary_Mid_Monthly_BDT"]]
    if len(sal) < 40:
        out["skill_salary"] = f"skipped: only {len(sal)} IT postings with usable salary (need 40+)"
        return
    rng = np.random.default_rng(42)
    rows = []
    has = skills[skills["Skill_Type"] != "soft"].groupby("Skill")["Job_ID"].apply(set)
    for skill, ids in has.items():
        w = sal[sal["Job_ID"].isin(ids)]["Salary_Mid_Monthly_BDT"].values
        wo = sal[~sal["Job_ID"].isin(ids)]["Salary_Mid_Monthly_BDT"].values
        if len(w) < min_n or len(wo) < min_n:
            continue
        diffs = [np.median(rng.choice(w, len(w))) - np.median(rng.choice(wo, len(wo))) for _ in range(boots)]
        rows.append((skill, len(w), np.median(w), np.median(wo), *np.percentile(diffs, [5, 95])))
    if not rows:
        out["skill_salary"] = "skipped: no skill reaches the minimum sample size"
        return
    t = pd.DataFrame(rows, columns=["skill", "n_with", "median_with", "median_without", "lo90", "hi90"])
    t["premium"] = t["median_with"] - t["median_without"]
    t = t.sort_values("premium")
    out["skill_salary"] = t.round(0).to_dict(orient="records")
    fig, ax = plt.subplots(figsize=(16, 10))
    y = np.arange(len(t))
    ax.errorbar(t["premium"], y, xerr=[t["premium"] - t["lo90"], t["hi90"] - t["premium"]],
                fmt="o", color=BLUE, ecolor="#9dc8f7", elinewidth=4, markersize=9)
    ax.axvline(0, color=INK, lw=1)
    ax.set_yticks(y, [f"{s} (n={n})" for s, n in zip(t["skill"], t["n_with"])])
    ax.set_xlabel("Median salary WITH skill minus WITHOUT (BDT/month) · bar = 90% bootstrap interval")
    ax.grid(axis="y", visible=False)
    finish(fig, ax, "Which skills come with higher advertised pay in IT roles?",
           "Association only: intervals crossing zero show no clear difference",
           "14_skill_salary_association", f"n = {len(sal)} IT postings with salary")


def run() -> None:
    for old in list(config.VISUALS.glob("13_*.png")) + list(config.VISUALS.glob("14_*.png")):
        old.unlink()
    jobs, skills = load()
    tfidf_terms(jobs)
    cluster_roles(jobs)
    da_vs_ds(jobs, skills)
    skill_salary(jobs, skills)
    (config.REPORTS / "advanced_summary.json").write_text(json.dumps(out, indent=2, default=str))
    print("Advanced analysis -> reports/advanced_summary.json")
    for k, v in out.items():
        if isinstance(v, str):
            print(f"  {k}: {v}")


if __name__ == "__main__":
    run()
