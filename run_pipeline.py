"""
One command for the whole project.

    python run_pipeline.py --pilot          # ~50 postings: test everything end to end
    python run_pipeline.py                  # full snapshot (~1,500 postings, ~1-2 h at a polite pace)
    python run_pipeline.py --skip-collect   # re-run cleaning + analysis on data you already have
    python run_pipeline.py --db bd_jobs     # also load PostgreSQL and run all SQL queries
    python run_pipeline.py --import-path data/raw/Cleaned_BDJobs.csv --db bd_jobs
                                            # use the secondary dataset instead of collecting

Run it once a week for 3-4 weeks to build the trend data (each run = one snapshot).
"""

import argparse
import shutil
import subprocess
import sys


def step(title: str) -> None:
    print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--max", type=int)
    ap.add_argument("--skip-collect", action="store_true")
    ap.add_argument("--skip-advanced", action="store_true")
    ap.add_argument("--db", help="PostgreSQL database name to load (must exist)")
    ap.add_argument("--import-path", help="import Cleaned_BDJobs.csv instead of collecting")
    a = ap.parse_args()

    if a.import_path:
        step("1. Import secondary dataset")
        if subprocess.call([sys.executable, "-m", "src.collection.import_cleaned_bdjobs",
                            "--path", a.import_path]) != 0:
            sys.exit("Import failed.")
    elif not a.skip_collect:
        step("1. Collect (robots.txt-gated)")
        cmd = [sys.executable, "-m", "src.collection.bdjobs_collector"]
        if a.pilot:
            cmd.append("--pilot")
        if a.max:
            cmd += ["--max", str(a.max)]
        if subprocess.call(cmd) != 0:
            sys.exit("Collection stopped - read the message above. Nothing else was run.")

    step("2. Clean")
    from src.preprocessing import clean
    clean.run()

    step("3. Exploratory analysis")
    from src.analysis import eda
    eda.run()

    if not a.skip_advanced:
        step("4. Advanced analysis")
        from src.analysis import advanced
        advanced.run()

    if a.db:
        step(f"5. PostgreSQL ({a.db})")
        if not shutil.which("psql"):
            sys.exit("psql not found on PATH - install PostgreSQL or add its bin folder to PATH.")
        for f in ["sql/01_create_tables.sql", "sql/02_load_data.sql"]:
            if subprocess.call(["psql", "-q", "-v", "ON_ERROR_STOP=1", "-d", a.db, "-f", f]):
                sys.exit(f"{f} failed")
        with open("reports/sql_results.txt", "w", encoding="utf-8") as fh:
            if subprocess.call(["psql", "-v", "ON_ERROR_STOP=1", "-d", a.db,
                                "-f", "sql/analysis_queries.sql"], stdout=fh):
                sys.exit("sql/analysis_queries.sql failed - see reports/sql_results.txt")
        print("All 31 queries ran -> reports/sql_results.txt")

    step("Done")
    print("Read: reports/cleaning_report.md, reports/findings_auto.md, visuals/*.png")
    print("Then: python scripts/execute_notebooks.py  (saves notebook outputs)")


if __name__ == "__main__":
    main()
