# Data Sources & Collection Strategy

## 0. Dataset used for the current analysis
**`Cleaned_BDJobs.csv`**: a secondary dataset of BDJobs listings supplied by the project author.

| Item | Value |
|---|---|
| Publisher / URL | _to be filled in: where the file was downloaded from_ |
| Licence | _to be confirmed; until then the data is not redistributed_ |
| Contents | 231,112 rows → 5,236 unique postings live on ~15 June 2026 |
| Audit | `reports/source_dataset_audit.md` (generated) |
| Import | `python -m src.collection.import_cleaned_bdjobs --path data/raw/Cleaned_BDJobs.csv` |

Private individuals named as posters are anonymised at import. The sections below describe how the project's own collector would gather fresh data.


_Research date: 2026-11-25. Re-check robots.txt and terms on the day you collect. They change._

## 1. Source assessment

| Source | Decision | Reason |
|---|---|---|
| **BDJobs** (bdjobs.com) | **Primary, conditional** | The country's largest job portal, with listings in every industry. Its public Terms & Conditions page (bdjobs.com/tos.asp) covers CV display and employer subscriptions. The part we reviewed **does not mention scraping, crawling or automated access**. But silence is not permission, so collection still depends on robots.txt (see `source_audit.py`) and a low request rate. Listings are public, with no login needed. |
| Chakri.com, Skill.jobs, Shomvob, nextjobz | **Secondary candidates** | Local portals. Shomvob leans toward blue-collar and entry-level work, which helps balance BDJobs' white-collar skew. The ToS for each is **not yet reviewed**, so find and record each one before collecting. |
| Company career pages (e.g. large software firms, banks, telcos) | **Supplementary, manual or small scripted** | Good for IT roles and work-mode detail. Check each site's robots.txt and terms one by one. |
| **LinkedIn** | **Excluded from automated collection** | Section 8.2 of the User Agreement bans bots, crawlers and scrapers. In the hiQ litigation the court held that LinkedIn can enforce this. Manual use is allowed: you may *read* postings as a normal user and record a small hand-collected sample (`Collection_Method = manual`), with the URL. |
| **Indeed** | **Excluded** | Its terms bar automated crawling without express permission. Its partner APIs serve employers, not search-result collection. Its Bangladesh coverage is also unverified. |
| **Glassdoor** | **Excluded** | Its terms ban automated agents without written permission. Its Bangladesh salary data is thin. |
| Third-party "BDJobs scraper" services (Apify actors etc.) | **Not used** | They are scrapers run by someone else. Using them moves the problem without solving it, and you can't document how they collect. |

### BDJobs robots.txt (checked 2026-11-25 via search-engine copy)
- The `User-agent: *` group disallows only internal folders (`/apps/`, `/class/`, `/css/`, `/Data/`, `/images/`, `/mis/` and similar). Job search and job-detail pages are **not** disallowed.
- Named crawlers (Googlebot, Bingbot, LinkedInBot …) are explicitly allowed. A comment in the file reads "All other agents will not spider". That comment has no effect on the rules, but it signals the site's preference, so we stay small, slow and identifiable.
- Some AI-assistant fetchers are blocked, which is why this collection runs on your own machine with your own User-Agent.
- The collector re-checks robots.txt **on every run** and stops if anything changes.

### Collection engine
[JobSpy](https://github.com/speedyapply/JobSpy) (MIT) reads the JSON search and detail endpoints the bdjobs.com website itself uses. Its BDJobs support was repaired in late 2026, after BDJobs rebuilt its site. We use JobSpy *without* its proxy feature.

## 2. Legitimate fallbacks (if BDJobs robots.txt disallows the paths we need)

1. **Ask BDJobs for research access.** BDJobs data has been used in research before, e.g. the IGC "DIVE" pilot study on Bangladesh labour-market dynamics. Email them from your student address, explain the non-commercial portfolio purpose, and ask for permission or an extract. A written "yes" is the strongest provenance you can have.
2. **Existing public datasets.** One example is a BDJobs listings dataset on Kaggle (`aryanrahman/bdjobs-all-job-listings-...`). Before using any dataset, check its **license**, its **collection date** (old data cannot speak about the 2026 market) and its **columns**. Cite it as a secondary source.
3. **Manual collection.** 300–500 postings, hand-recorded with `data/manual/manual_entry_template.csv` over 2–3 weeks. That is slow but fully clean, and enough for a credible portfolio project if stated honestly.
4. **Aggregate context.** Published statistics such as BBS Labour Force Survey tables and ILO figures can frame findings. They can't replace postings.

## 3. Sampling strategy and why it matters

**Do not collect by keyword search alone.** If we only search "data analyst" or "python", IT will look like the biggest industry because we chose it. That answers objective #1 ("which industries hire most") wrongly.

Plan:

1. **Full snapshot.** Collect *all* active listings across *every* BDJobs category within one collection window. This gives an unbiased industry, location and company picture. BDJobs typically shows a few thousand live listings at a time, so one snapshot can reach the 500–1,500 target.
2. **IT deep-dive subset.** Tag IT and data roles in the snapshot (Phase 3). If there are too few, run extra targeted collection, **flagged** as `Snapshot_ID = <week>-it-boost`, and keep it out of industry-share calculations.
3. **Repeat weekly, 3–4 times.** One snapshot shows a *distribution*, not a *trend*. Weekly snapshots (`Snapshot_ID = 2026-W48`, `2026-W49` …) let us talk honestly about change. The same `Source_Job_ID` across weeks is the same ad, not a new job. Dedupe on it.
4. **Start small.** First run: 1 category, about 50 postings. Validate the schema, then scale.

## 4. Collection rules (hard-coded in Phase 2)

- Read robots.txt first. Obey `Disallow` and `Crawl-delay`. If robots.txt is unreachable or refused, **do not collect**.
- Send at most **1 request every 3–5 seconds**, one connection, during off-peak hours (late night, Bangladesh time).
- Use an honest User-Agent with your GitHub URL and email.
- **Do not log in, solve CAPTCHAs, rotate IPs, use proxies, or spoof browsers.** If the site blocks us, we stop and use a fallback.
- Cache every fetched page locally (`data/raw/`) so nothing is fetched twice.
- **Never store recruiter emails, phone numbers or names.**
- Record `Source_Website`, `Original_Job_URL`, `Collection_Date` and `Collection_Method` on every row.

## 5. Redistribution policy (GitHub)

Job descriptions are third-party text. The repo will publish:

- ✅ code, SQL, notebooks, charts, findings
- ✅ a **derived** table, `jobs_public.csv`: titles, company, category, location, salary numbers, extracted skill tags, dates, URL. No full descriptions.
- ❌ raw HTML/JSON and full `Job_Description` text (kept local, git-ignored)

Anyone can rebuild the full dataset by running the collection code.
