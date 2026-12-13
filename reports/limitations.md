# Limitations

## 1. Data source
1. **Secondary dataset.** The analysis uses `Cleaned_BDJobs.csv`, which I did not collect. Its publisher and licence are **not yet confirmed** (`docs/data_sources.md`). Until they are, the raw and processed data are not published; only code, aggregate results and charts are.
2. **Undocumented construction.** The file repeats each posting about 44 times with different `job_category` labels, which looks like rebalancing for a machine-learning task. I reversed this by de-duplicating on the posting's own fields (231,112 rows → 5,236 postings). If two genuinely different ads shared every one of those 12 fields, they would be merged; this is unlikely, but it can't be ruled out.
3. **Category names are mine.** The file gives only numeric `cat_id` codes. Names were assigned from each code's most frequent job titles (`reports/source_dataset_audit.md`).
4. **One snapshot.** Ads live on ~15 June 2026. That excludes seasonality (Eid, the June fiscal year-end) and trends over time.

## 2. Coverage
1. **Platform bias.** BDJobs mostly carries formal, white-collar, urban jobs. Informal-sector hiring, which is most of Bangladesh's employment, is barely visible online. Findings describe *online formal-sector postings*.
2. **Postings ≠ hires.** One ad may fill several vacancies (20,361 advertised in total) or none.

## 3. Measurement (measured on this dataset)
| Issue | Size | Handling |
|---|---|---|
| Salary not disclosed | 72.5 % of ads | excluded from salary statistics; never imputed; n always shown |
| Disclosure varies by level | entry 39 % vs senior 17 % | stated next to salary results |
| No real description text | 82.7 % of ads | skills counted as lower bounds; three skill charts suppressed |
| Industry unclassified | 34 % | mostly conglomerates; shown in charts, not hidden |
| Title family "Other" | 11.6 % | listed in notebook 02 |
| Experience not stated | 15.7 % | separate "Not stated" level |
| Education not stated | 27.6 % | separate category |
| Work mode not stated | 25.0 % | not assumed on-site |
| Location unclear | 2.2 % | separate category |
| Mostly-Bangla ads | 9.4 % | Bangla title rules added; skill detection weaker |
| Content duplicates / reposts | 0.6 % / 0.3 % | duplicates excluded; reposts flagged |
| High-salary outliers | 55 ads (3×IQR within job family) | kept but flagged; excluded from medians |

## 4. Method
1. **Rule-based classification** (titles, industries, skills, fields of study) is transparent but imperfect. A text-clustering check agrees only weakly with the title families (ARI 0.13), because the available text is mostly degree requirements that cut across titles.
2. **Salary** = midpoint of the advertised range, assumed monthly (BDJobs' default unit). Advertised pay is not necessarily the pay that was agreed.
3. **USD conversion** (none needed in this dataset) would use 124.35 BDT (Bangladesh Bank, 08-Nov-2026).
