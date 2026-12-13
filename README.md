# Bangladesh Job Market Intelligence

**What does Bangladesh's online job market ask for?** An analysis of 5,205 BDJobs postings live in June 2026, exploring industries, qualifications, advertised salaries, skills, and opportunities for fresh graduates.

`Python` · `pandas` · `Matplotlib` · `scikit-learn` · `PostgreSQL` · `Power BI` · `Jupyter` · `pytest`

## Project Overview

This project analyzes Bangladesh's online job market using a secondary dataset of BDJobs advertisements. It combines Python-based data processing, exploratory and advanced analysis, PostgreSQL queries, and an interactive Power BI dashboard.

The goal is to identify hiring patterns, understand employer requirements, examine salary transparency, and explore opportunities for entry-level candidates.

## Dashboard Preview

An interactive Power BI report was developed with three pages:

1. **Job Market Overview** — job postings, industries, locations, employment types, and employers.
2. **Skills Demand** — extracted skills, skill categories, programming languages, and analytics skills.
3. **Salary & Career Insights** — salary patterns, experience requirements, work arrangements, and education requirements.

**Dashboard files:**
- [View Power BI Dashboard (PDF)](powerbi/Bangladesh_Job_Market_Intelligence.pdf)
- Power BI editable report: Available on request (`.pbix` file is not included in this repository).

## Headline Findings

- **Marketing/Sales is the biggest job function** at 17% of advertisements. By industry, Garments & Textile (11%) and Pharma & Healthcare (10%) lead.
- **Only 27.5% of advertisements disclose salary.** Median advertised monthly pay: Tk 18,500 entry-level, Tk 27,500 mid-level, and Tk 46,250 senior-level.
- **31.5% of advertisements are open to fresh graduates.** A bachelor's degree is the most common requirement (46%), and BBA/MBA is the most requested field of study.
- **Remote work is rare:** 0.9% remote and 0.3% hybrid. Dhaka division accounts for approximately 63% of postings.
- **Data careers:** Data Analyst postings outnumber Data Scientist postings approximately 5 to 1 (22 vs. 4).

Full analysis:
- [Findings](reports/findings.md)
- [Project Report](reports/project_report.md)
- [Limitations](reports/limitations.md)

## Data

**Source:** `Cleaned_BDJobs.csv`, a secondary dataset of BDJobs listings. Publisher and licence details remain to be confirmed.

Before analysis, the dataset was audited:

- 231,112 rows contained only **5,236 unique postings**. Each posting was repeated approximately 44 times with a different `job_category` label, so that column was identified as an artefact and discarded.
- `cat_id`, which is constant within each posting, was used as the actual BDJobs category.
- The dataset represents advertisements live around 15 June 2026.
- 83% of advertisements have no description text, limiting skill analysis.
- Names of private individuals who posted advertisements were removed during import.

The raw dataset is **not redistributed** until its licence is confirmed. It is excluded from Git using `.gitignore`.

The repository also contains a collector for obtaining BDJobs data. See [Data Sources](docs/data_sources.md) for details and collection limitations.

## Questions Answered

| # | Research Question | Analysis |
|---|---|---|
| 1 | Which industries hire the most? | Industry distribution |
| 2 | What skills and qualifications are requested? | Skills and fields of study |
| 3 | Which programming languages are mentioned? | Skill extraction and SQL |
| 4 | How do advertised salaries vary? | Salary analysis |
| 5 | How do salaries differ by experience level? | Entry, mid, and senior comparisons |
| 6 | Which companies advertise the most jobs? | Employer analysis |
| 7 | How common are remote, hybrid, and on-site jobs? | Work-mode analysis |
| 8 | What education requirements are common? | Education analysis |
| 9 | How many jobs are open to fresh graduates? | Entry-level analysis |
| 10 | How do Data Analyst and Data Scientist opportunities compare? | IT job analysis |

## Data Pipeline

```text
BDJobs Dataset
      |
      v
Import and Data Audit
      |
      v
Data Cleaning and Preprocessing
      |
      v
Exploratory Data Analysis
      |
      v
Advanced Analysis
      |
      v
PostgreSQL Database
      |
      v
SQL Analysis
      |
      v
Power BI Dashboard
```

### Main Technologies

| Stage | Tools |
|---|---|
| Data processing | Python, pandas, NumPy |
| Data visualization | Matplotlib |
| Advanced analysis | scikit-learn |
| Database | PostgreSQL |
| Analytical queries | SQL |
| Interactive reporting | Power BI |
| Development and testing | Jupyter, pytest |

### Main Source Files

| Component | Files |
|---|---|
| Import and collection | `src/collection/import_cleaned_bdjobs.py`, `bdjobs_collector.py` |
| Cleaning | `src/preprocessing/clean.py`, `parsers.py`, `taxonomy.py` |
| Analysis | `src/analysis/eda.py`, `advanced.py` |
| SQL | `sql/01_create_tables.sql`, `02_load_data.sql`, `analysis_queries.sql` |
| Dashboard | `powerbi/BUILD_GUIDE.md`, `powerbi/theme.json` |

## Reproducing the Project

Clone the repository:

```bash
git clone https://github.com/Lem0nade69/bangladesh-job-market-intelligence.git

cd bangladesh-job-market-intelligence
```

Create and activate a virtual environment:

```bash
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS/Linux
source .venv/bin/activate
```

Install dependencies and run tests:

```bash
pip install -r requirements.txt
pytest -q
```

The test suite contains 33 tests.

**Dataset requirement:** The original `Cleaned_BDJobs.csv` file is not included in this repository. You must independently obtain an authorized copy and place it in `data/raw/` before running the full import pipeline.

Then run:

```bash
python run_pipeline.py --import-path data/raw/Cleaned_BDJobs.csv --db bd_jobs
```

PostgreSQL is required for database loading and SQL analysis.

## Method Highlights

- **Data auditing before analysis:** Identified and investigated the unusual duplication pattern in the source dataset.
- **No invented salary figures:** Undisclosed salaries are never imputed.
- **Small-sample protection:** Salary statistics are suppressed for groups with fewer than 10 valid observations.
- **Transparent classification:** Job titles, industries, skills, and fields of study are classified using documented rules in `taxonomy.py`.
- **Evidence-based reporting:** Some skill and language analyses are limited or omitted when sample sizes are insufficient.
- **Cross-validation:** SQL and Python outputs were compared for consistency.

## Repository Structure

```text
data/         raw (excluded) · interim · processed
docs/         data sources and ethics documentation
notebooks/    data import · cleaning · EDA · advanced analysis
src/          collection · preprocessing · analysis
sql/          database schema · loader · analytical queries
powerbi/      Power BI report · PDF export · build guide · theme
reports/      findings · project report · limitations · audits
visuals/      analytical charts
tests/        automated tests
```

## Limitations

- The dataset is a snapshot, not a continuous record of all Bangladesh job advertisements.
- The source licence and publisher details require confirmation.
- Missing job descriptions limit the reliability and coverage of extracted skills.
- Salary analysis covers only advertisements with usable disclosed salary information.
- Small sample sizes restrict some advanced comparisons.

See [reports/limitations.md](reports/limitations.md) for further details.

## Author

**Fahim Shahriar Limon**

Computer Science & Engineering

- [https://www.linkedin.com/in/fahim-shahriar-limon-659473380/](Linkedin)
- [https://github.com/Lem0nade69](Github)

---

*This project is an independent analysis of a secondary job-advertisement dataset. Its findings should not be interpreted as a complete census of Bangladesh's labour market.*