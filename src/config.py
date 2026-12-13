"""Project-wide settings. Change values here, not inside the modules."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA = REPO_ROOT / "data"
RAW = DATA / "raw"
INTERIM = DATA / "interim"
PROCESSED = DATA / "processed"
VISUALS = REPO_ROOT / "visuals"
REPORTS = REPO_ROOT / "reports"

# --- Collection ----------------------------------------------------------
USER_AGENT = ("BDJobMarketResearch/0.1 "
              "(+https://github.com/YOUR_GITHUB_USERNAME/bangladesh-job-market-intelligence; "
              "contact: YOUR_EMAIL)")
SECONDS_BETWEEN_REQUESTS = 5      # pause between search-page batches
BATCH_SIZE = 20                   # postings requested per batch
MAX_POSTINGS_PER_RUN = 1500

# --- Salary normalisation --------------------------------------------------
# Bangladesh Bank weighted average rate, 08-Nov-2026: 1 USD = 124.35 BDT.
# Update to the rate on your collection date and note it in reports/limitations.md.
USD_TO_BDT = 124.35
WORK_HOURS_PER_MONTH = 8 * 22     # for hourly rates
# Monthly BDT outside this range is treated as a parsing error, not a real salary.
PLAUSIBLE_MONTHLY_BDT = (3_000, 2_000_000)

# --- Experience levels (years of minimum experience) -------------------------
ENTRY_MAX_YEARS = 1     # 0-1  -> Entry
MID_MAX_YEARS = 4       # 2-4  -> Mid, 5+ -> Senior
