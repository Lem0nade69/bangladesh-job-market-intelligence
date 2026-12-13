# Bangladesh Job Market Intelligence: Project Report

**Author:** Thamim Khan · Roll 2123027
**Data:** 5,205 unique BDJobs postings live on ~15 June 2026
**Tools:** Python (pandas, NumPy, Matplotlib, scikit-learn) · PostgreSQL · Power BI · Jupyter · Git

---

## 1. Objective
Describe what Bangladesh's online formal job market asks for: which industries and functions hire, where, under what arrangements, with what qualifications, at what advertised pay, and how open it is to fresh graduates and data/IT careers.

## 2. Data
### 2.1 Source
The analysis uses `Cleaned_BDJobs.csv`, a secondary dataset of BDJobs listings (publisher and licence to be confirmed). The project also includes a robots.txt-gated collector for future refreshes. LinkedIn, Indeed and Glassdoor were excluded because their terms forbid automated collection.

### 2.2 Audit before use
| Finding | Evidence | Consequence |
|---|---|---|
| 231,112 rows but 5,236 unique postings | grouping on 12 posting fields | collapsed to one row per posting |
| `job_category` is an artefact | each posting carries a median of 44 of the 45 labels | column discarded |
| `cat_id` is reliable | exactly 1 value per posting | used as BDJobs category; names assigned from top titles |
| Snapshot date ~15 Jun 2026 | min deadline 2026-06-15; max publish 2026-06-15 07:52 UTC | treated as one snapshot |
| `jobdescription` mostly copies `edurec` | 82.7 % have no real description | skill analysis limited; fields of study added |
| `salary_isnegotiable` always False | constant column | not used; salary 0 = not disclosed |
| Private individuals named as posters | "Posted by <name>" in short ads | replaced with "Confidential" at import |

## 3. Method
**Pipeline:** `import → clean → EDA → advanced → PostgreSQL → Power BI`, one command (`run_pipeline.py`), 33 automated tests.

**Cleaning decisions**
- *Salary:* parsed to monthly BDT; `0` = not disclosed; medians only; groups with n < 10 suppressed; implausible values (outside 3k–2M BDT/month) treated as errors; 3×IQR outliers within a job family flagged.
- *Experience level:* by minimum years: 0–1 Entry, 2–4 Mid, 5+ Senior. Title words are used only when years are missing.
- *Education:* lowest qualification mentioned, plus the field(s) of study.
- *Industry:* employer name → BDJobs category (only where it implies an industry) → job title. A category such as "Accounting/Finance" is a job function, not an industry.
- *Titles:* ~45 rule-based families including Bangla titles; skilled-trade categories fill unrecognised titles.
- *Location:* 64 districts → 8 divisions, plus ~80 Dhaka neighbourhoods and spelling variants.
- *Duplicates:* same title + original poster + location + text → `Is_Duplicate` (0.6 %).

**Evidence thresholds:** a chart is drawn only if the evidence supports it. Programming-language, skill-combination and role-skill charts were suppressed: the top language had 5 mentions in 212 IT ads, and no skill pair appeared more than 3 times.

## 4. Results
Full list with figures: `reports/findings.md`. Highlights:

| Question | Answer |
|---|---|
| Industries hiring most | Garments & Textile 11.1 %, Pharma & Healthcare 10.2 %, Manufacturing & FMCG 8.2 % (34 % unclassified) |
| Largest job function | Marketing/Sales, 17.0 % of ads |
| Most requested qualification | Bachelor's (46.1 %); field: Business (BBA/MBA), 1,264 ads |
| Technical skills | rarely stated (136 ads); ERP/SAP, digital-marketing tools, Excel lead |
| Programming languages | insufficient evidence in this dataset |
| Salary | 27.5 % disclose; median Tk 23,000/month |
| Entry vs mid vs senior | Tk 18,500 → 27,500 → 46,250 (n = 470 / 490 / 214) |
| Top companies | fragmented: top 10 employers = 4.0 % of ads |
| Remote / hybrid / on-site | 0.9 % / 0.3 % / 73.9 % (25 % not stated) |
| Fresh graduates | 31.5 % of ads; IT (39 %) among the most open sectors |
| Data vs other IT roles | 212 IT ads; Data Analyst 22 vs Data Scientist 4 |
| Location | Dhaka division ~63 % |

![Salary by experience](../visuals/05_salary_by_experience.png)

## 5. SQL analysis
31 queries in `sql/analysis_queries.sql` (CTEs, window functions such as `RANK`, `DENSE_RANK`, `ROW_NUMBER`, `LAG`, `PERCENTILE_CONT`, self-joins, lift, `unnest`). All run on the loaded database (`reports/sql_results.txt`). The salary medians and counts match the Python results exactly.

## 6. Advanced analysis
TF-IDF + KMeans (k = 8) on the available text found clusters defined by **required degree** (medicine, BBA/marketing, accounting, textile, HR, academia). Agreement with title families is low (ARI 0.13), which shows that degree requirements cut across job titles. That justified analysing fields of study separately. The Data Analyst vs Data Scientist and skill–salary analyses were skipped for lack of evidence.

## 7. Limitations
See `reports/limitations.md`. In short: secondary data with unconfirmed licence, one snapshot, formal-sector bias, 72.5 % of salaries undisclosed, and little skill text.

## 8. Recommendations
**For job seekers (especially fresh graduates)**
1. Sales and marketing roles are the largest entry route into formal employment, and the most open to freshers.
2. A bachelor's degree is the effective entry ticket. Engineering degrees (civil, EEE, mechanical) and accounting come with the highest disclosed medians.
3. For data careers, aim for **analyst** roles first; data scientist postings are rare locally.
4. Expect on-site work in Dhaka; remote roles are under 1.5 % of ads.

**For this project's next iteration**
1. Run the included collector weekly for 4+ weeks to add descriptions (skills) and trends.
2. Confirm the dataset licence, then publish `jobs_public.csv`.

## 9. Reproducibility
```bash
pip install -r requirements.txt
python -m src.collection.import_cleaned_bdjobs --path data/raw/Cleaned_BDJobs.csv
python run_pipeline.py --skip-collect --db bd_jobs
pytest -q
```
