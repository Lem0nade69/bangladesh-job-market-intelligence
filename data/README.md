# Data

| Folder | Contents | In Git? |
|---|---|---|
| `raw/` | `Cleaned_BDJobs.csv` (secondary dataset), or unmodified collector responses | No |
| `raw/robots/` | Dated copies of each site's robots.txt (evidence of permission) | Yes |
| `interim/` | Parsed but uncleaned tables | No |
| `processed/` | Cleaned analysis tables. Only `jobs_public.csv` (no descriptions) is published | Partly |
| `manual/` | Hand-recorded postings from `manual_entry_template.csv` | Yes, minus `Job_Description` |

## Schema

The single source of truth is `src/collection/schema.py`. Print it with:

```bash
python -m src.collection.schema
```

Key design choices beyond the original brief:

- **Raw + derived pairs** (`Salary_Raw` → `Minimum_Salary`…, `Experience_Raw` → `Minimum_Experience`…, `Location_Raw` → `Location`). Cleaning never overwrites what the source said.
- **`Salary_Disclosed`.** Many Bangladeshi postings say "Negotiable". These are kept as rows with `Salary_Disclosed = False`. They are never dropped and never imputed. Salary statistics use only disclosed rows, and always report *n*.
- **`Snapshot_ID`, `Content_Hash`, `Duplicate_Group_ID`** support repeat collection and duplicate detection.
- **`Collection_Method`** separates scripted from manual records.
- **`Company_Anonymous`.** Confidential employers are common. They count toward totals but are excluded from "top hiring companies".

## Provenance

Every row carries `Source_Website`, `Original_Job_URL`, `Collection_Date` and `Collection_Method`. Collection rules and source decisions are in `docs/data_sources.md`.
