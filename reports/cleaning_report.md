# Cleaning report
_Generated 2026-12-10 by `src/preprocessing/clean.py`._

## Inputs
- `cleaned_bdjobs_2026-06-15.csv`: 5236 rows

## Duplicates
- Exact repeats of the same ad within one snapshot removed: 0
- Ads seen in more than one snapshot (kept once, `Snapshots_Seen` > 1): 0
- **Unique postings after de-duplication: 5236**
- Same text under a different ID (`Is_Duplicate`, excluded from counts): 31 (0.6%)
- Likely reposts (same title + company + location, `Is_Repost_Suspect`): 16 (0.3%)

## Missing values in source fields (before parsing)
| Field | Missing | Missing_% |
|---|---|---|
| Company_Name | 0 | 0.0 |
| Source_Category | 0 | 0.0 |
| Location_Raw | 0 | 0.0 |
| Employment_Type | 0 | 0.0 |
| Work_Mode | 1323 | 25.3 |
| Experience_Raw | 1143 | 21.8 |
| Salary_Raw | 3801 | 72.6 |
| Education_Raw | 1461 | 27.9 |
| Job_Description | 4329 | 82.7 |
| Posting_Date | 0 | 0.0 |
| Application_Deadline | 0 | 0.0 |
| Vacancies | 3 | 0.1 |

## Salary
- Disclosed: 1435 (27.4%)
- `not_disclosed`: 3801
- `ok`: 1380
- `high_outlier`: 55
- Salary statistics use only rows with `Salary_Flag == 'ok'`. Not-disclosed salaries are never imputed.
- USD converted at 124.35 BDT (Bangladesh Bank, 08-Nov-2026); yearly ÷ 12; hourly × 176.

## Classification coverage
- Job_Title_Std = 'Other': 607 (11.6%)
- Industry = 'Unclassified': 1788 (34.1%)
- Industry decided by: company_name 2329, none 1788, site_category 843, title_family 276
- Experience_Level = 'Not stated': 820 (15.7%)
- Location unclear: 113 (2.2%)
- Mostly-Bangla postings (skills under-detected): 492 (9.4%)
- Postings with zero skills detected: 5112 (97.6%)

## Schema validation
- Passed

## Decisions
- One analysis row per BDJobs ID; the latest snapshot's version wins (deadlines/salaries can be edited).
- Confidential employers count toward totals but not toward company rankings.
- Experience level is decided by minimum years (0–1 Entry, 2–4 Mid, 5+ Senior); title words only when years are missing.
- Education = the lowest qualification mentioned (the minimum needed to apply).
- Salary outliers: implausible values (outside 3,000–2,000,000 BDT/month) are parsing errors; 3×IQR outliers within a job family (n ≥ 8) are kept but flagged.