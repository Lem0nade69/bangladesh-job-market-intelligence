# Power BI dashboard: build guide

A `.pbix` file can only be built in Power BI Desktop (Windows). This guide gives you every table, relationship, measure and visual, so the build is mechanical: about 2–3 hours.

**Data source** (after running the pipeline): `data/processed/jobs_public.csv`, `job_skills.csv`, `observations.csv`, or the PostgreSQL views `v_jobs`, `job_skills` and `observations` if you loaded the database.

## 1. Load and model

1. **Get data → Text/CSV** → `jobs_public.csv` → **Transform Data**:
   - Set the types: dates (`Posting_Date`, `Application_Deadline`, `Collection_Date`, `First_Seen`, `Last_Seen`), decimals for salary columns, whole numbers for `Vacancies`, True/False for every `Is_*`, `Salary_Disclosed`, `Fresher_Allowed` and `Company_Anonymous`.
   - **Filter `Is_Duplicate` = FALSE.** Duplicate ads never reach the model.
   - Rename the query to `Jobs`.
2. Load `job_skills.csv` as `Skills` and `observations.csv` as `Observations`.
3. **Model view:** `Jobs[Job_ID]` 1 → * `Skills[Job_ID]` and 1 → * `Observations[Job_ID]`. Set cross-filter direction to **Both** on `Skills` so skill slicers filter jobs.
4. Add a sort-order column to `Jobs` so experience levels sort correctly:

```DAX
Level_Order = SWITCH(Jobs[Experience_Level], "Entry", 1, "Mid", 2, "Senior", 3, 4)
```

Select `Experience_Level` → Column tools → **Sort by column** → `Level_Order`. Do the same for `Education_Requirements` (SSC=1 … PhD=6).

## 2. Measures

Create a `_Measures` table (Enter data → empty) and add:

```DAX
Postings = COUNTROWS(Jobs)

Named Employers =
    CALCULATE(DISTINCTCOUNT(Jobs[Company_Name]), Jobs[Company_Anonymous] = FALSE())

Vacancies (est.) = SUMX(Jobs, COALESCE(Jobs[Vacancies], 1))

% of Postings =
    DIVIDE([Postings], CALCULATE([Postings], ALLSELECTED(Jobs)))

Salary n =
    CALCULATE([Postings], Jobs[Salary_Flag] = "ok")

% Salary Disclosed =
    DIVIDE(CALCULATE([Postings], Jobs[Salary_Disclosed] = TRUE()), [Postings])

-- Never show a salary statistic from fewer than 10 postings
Median Salary =
    IF([Salary n] >= 10,
       CALCULATE(MEDIAN(Jobs[Salary_Mid_Monthly_BDT]), Jobs[Salary_Flag] = "ok"))

P25 Salary =
    IF([Salary n] >= 10,
       CALCULATE(PERCENTILE.INC(Jobs[Salary_Mid_Monthly_BDT], 0.25), Jobs[Salary_Flag] = "ok"))

P75 Salary =
    IF([Salary n] >= 10,
       CALCULATE(PERCENTILE.INC(Jobs[Salary_Mid_Monthly_BDT], 0.75), Jobs[Salary_Flag] = "ok"))

Salary Label =
    IF(ISBLANK([Median Salary]),
       "Too few disclosed salaries (n=" & [Salary n] & ")",
       "Tk " & FORMAT([Median Salary], "#,0") & "  (n=" & [Salary n] & ")")

Postings with Skill = DISTINCTCOUNT(Skills[Job_ID])

% Postings with Skill =
    DIVIDE([Postings with Skill], CALCULATE([Postings], ALLSELECTED(Skills)))

Entry-level Postings =
    CALCULATE([Postings], FILTER(Jobs, Jobs[Experience_Level] = "Entry" || Jobs[Fresher_Allowed]))

% Entry-level = DIVIDE([Entry-level Postings], [Postings])

% Remote or Hybrid =
    DIVIDE(CALCULATE([Postings], Jobs[Work_Mode] IN {"Remote", "Hybrid"}), [Postings])
```

> **Why medians and not averages:** a few very high salaries pull the average up, so the median is the honest "typical" value. Every salary visual shows `Salary n`, and the measures return blank below n = 10. That meets the brief's "no misleading salary averages" rule.

## 3. Pages

Canvas 1280×720. Theme: View → Themes → Browse → `powerbi/theme.json`.
Put one slicer row on every page, **synced** across pages (View → Sync slicers): `Industry`, `Division`, `Experience_Level`, `Is_IT_Role`, `Snapshot_ID`.

### Page 1: Bangladesh Job Market Overview
| Visual | Fields |
|---|---|
| 4 cards | `Postings`, `Named Employers`, `% Salary Disclosed`, `% Remote or Hybrid` |
| Bar chart (horizontal) | Y `Industry`, X `Postings`; top 12 via the Filters pane (Top N) |
| Filled map *or* bar chart | `Division` → `Postings` (maps need location data; the bar chart is the safer choice) |
| Bar chart | `Employment_Type` → `Postings` |
| Table | Top 15 `Company_Name` (filter `Company_Anonymous` = False) with `Postings`, `Vacancies (est.)` |
| Bar chart | `Source_Category` (BDJobs job function) → `Postings`, Top 15; legend `Category_Group` |

### Page 2: Skills Demand
| Visual | Fields |
|---|---|
| Bar chart | `Skills[Skill]` → `% Postings with Skill`; visual filter `Skill_Type` ≠ soft, Top 20 |
| Bar chart | Same, with filter `Skill_Type` = language and page filter `Is_IT_Role` = True |
| Bar chart | Filter `Skill` in Excel, Advanced Excel, SQL, Power BI, Tableau, Python, Statistics (data analytics skills) |
| Matrix (heat map) | Rows `Skill`, Columns `Job_Title_Std` (IT families), Values `% Postings with Skill`; conditional formatting → background colour scale (white → dark blue) |
| Slicer | `Skills[Requirement]` (Required / Preferred) |

**Fields of study** (this dataset's strongest qualification signal). In Power Query, duplicate `Jobs`, keep `Job_ID` and `Fields_Of_Study`, use **Split Column → By delimiter "|" → into Rows**, remove blanks, and name the result `Fields`. Relate `Fields[Job_ID]` → `Jobs[Job_ID]`. Then add a bar chart: `Fields[Fields_Of_Study]` → count of `Job_ID`.

**Skill visuals with the Cleaned_BDJobs data:** only 136 ads name a technical skill. Add a text box saying so above the skills visuals, or replace them with the Fields chart. Don't present a top-skills chart built on a handful of mentions as market demand.

### Page 3: Salary Intelligence
Put a text box at the top: *"Only X% of postings disclose salary. Figures below use those postings only; groups with fewer than 10 are hidden."* Bind X with a card showing `% Salary Disclosed`.

| Visual | Fields |
|---|---|
| Card | `Salary Label` |
| Column chart (histogram) | Create a group on `Salary_Mid_Monthly_BDT` (bin size 10,000) → `Salary n` |
| Clustered bar | `Experience_Level` → `P25 Salary`, `Median Salary`, `P75 Salary` |
| Bar chart | `Industry` → `Median Salary`; tooltip `Salary n` |
| Table | `Job_Title_Std`, `Salary n`, `Median Salary`, `P25`, `P75`; filter `Salary n` ≥ 10 |

### Page 4: Career Opportunities
| Visual | Fields |
|---|---|
| Cards | `Entry-level Postings`, `% Entry-level` |
| Bar chart | `Industry` → `% Entry-level` (visual filter: `Postings` ≥ 20) |
| Bar chart | Skills for freshers: `Skill` → `Postings with Skill`, page filter `Fresher_Allowed` = True |
| Column chart | `Education_Requirements` → `Postings` (sorted by level) |
| Donut → **use a bar chart instead** | `Work_Mode` → `Postings` (bars compare more accurately) |
| Table | Entry-level IT jobs: `Job_Title`, `Company_Name`, `Location`, `Application_Deadline`, `Original_Job_URL` (Data category → Web URL, so it is clickable) |

### Drill-down
- Page 1 industry bar: add `Job_Title_Std` under `Industry` on the axis, then turn on drill-down.
- Right-click → **Drill through** page "Job detail", with `Job_Title_Std` as the drill-through field, showing the table of matching postings.

## 4. Validation before publishing
- [ ] Card `Postings` = "Unique postings" minus duplicates in `reports/cleaning_report.md`
- [ ] Industry counts match SQL **Q02**; median salary by level matches **Q16**
- [ ] With every slicer set to a small group, salary visuals show "Too few…", not a number
- [ ] No visual shows `Job_Description` (it's not in the public file)
- [ ] File → Export → PDF, and screenshot each page into `visuals/dashboard_page_N.png` for the README

## 5. Committing the .pbix
The `.pbix` embeds the data. Because it's built only from `jobs_public.csv` (no descriptions), it's safe to commit: remove the `powerbi/*.pbix` line from `.gitignore`.
