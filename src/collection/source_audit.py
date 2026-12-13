"""
Phase 1 - Source audit.

For every source in config/sources.yaml this script:
  1. Downloads the host's robots.txt (one polite request per host).
  2. Saves a dated copy to data/raw/robots/ as evidence.
  3. Checks whether each planned test path is allowed for our user agent.
  4. Records any Crawl-delay.
  5. Writes a summary CSV to reports/source_audit_<YYYY-MM-DD>.csv.

It does NOT fetch any job pages. It only reads robots.txt.

Interpretation of robots.txt HTTP status (conservative, close to RFC 9309):
  200            -> parse rules
  404 / 410      -> no robots.txt; robots allows everything (ToS still applies)
  401 / 403      -> treat as "disallow all" (we were refused)
  5xx / network  -> treat as "disallow all" (unreachable = assume no permission)

Usage (from the repo root):
    python -m src.collection.source_audit
    python -m src.collection.source_audit --config config/sources.yaml
"""

from __future__ import annotations

import argparse
import csv
import time
from dataclasses import dataclass, asdict
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
REQUEST_TIMEOUT = 20      # seconds
PAUSE_BETWEEN_HOSTS = 3   # seconds; be polite even when only reading robots.txt


@dataclass
class AuditRow:
    source: str
    host: str
    status: str
    robots_http_status: str
    robots_verdict: str     # parsed / missing / refused / unreachable
    path: str
    allowed: bool
    crawl_delay: str
    tos_url: str
    audit_date: str
    note: str


def build_parser(robots_text: str | None, verdict: str) -> RobotFileParser:
    """Return a RobotFileParser in the right state for the robots.txt outcome."""
    rp = RobotFileParser()
    if verdict == "parsed":
        rp.parse(robots_text.splitlines())
    elif verdict == "missing":
        rp.allow_all = True
    else:  # refused / unreachable
        rp.disallow_all = True
    return rp


def classify_status(http_status: int | None) -> str:
    if http_status is None:
        return "unreachable"
    if http_status == 200:
        return "parsed"
    if http_status in (401, 403):
        return "refused"
    if 400 <= http_status < 500:
        return "missing"
    return "unreachable"


def fetch_robots(host: str, user_agent: str) -> tuple[int | None, str | None, str]:
    url = host.rstrip("/") + "/robots.txt"
    try:
        r = requests.get(url, headers={"User-Agent": user_agent}, timeout=REQUEST_TIMEOUT)
        return r.status_code, r.text, ""
    except requests.RequestException as exc:
        return None, None, f"{type(exc).__name__}: {exc}"


def save_robots_copy(host: str, text: str, today: str) -> Path:
    out_dir = REPO_ROOT / "data" / "raw" / "robots"
    out_dir.mkdir(parents=True, exist_ok=True)
    safe = urlparse(host).netloc.replace(":", "_")
    path = out_dir / f"{safe}_{today}.txt"
    path.write_text(text, encoding="utf-8")
    return path


def audit(config_path: Path) -> list[AuditRow]:
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    ua = cfg["user_agent"]
    if "YOUR_" in ua:
        print("WARNING: edit user_agent in config/sources.yaml (GitHub URL + email) "
              "before running real collection.\n")
    today = date.today().isoformat()
    rows: list[AuditRow] = []

    for i, src in enumerate(cfg["sources"]):
        if i:
            time.sleep(PAUSE_BETWEEN_HOSTS)
        host = src["host"]
        print(f"[{i + 1}/{len(cfg['sources'])}] {src['name']}: {host}/robots.txt")
        code, text, err = fetch_robots(host, ua)
        verdict = classify_status(code)
        if verdict == "parsed" and text:
            save_robots_copy(host, text, today)
        rp = build_parser(text, verdict)
        delay = rp.crawl_delay(ua) if verdict == "parsed" else None

        for path in src.get("test_paths", []):
            allowed = rp.can_fetch(ua, host.rstrip("/") + path)
            rows.append(AuditRow(
                source=src["name"],
                host=host,
                status=src["status"],
                robots_http_status=str(code) if code is not None else "error",
                robots_verdict=verdict,
                path=path,
                allowed=allowed,
                crawl_delay=str(delay) if delay is not None else "",
                tos_url=src.get("tos_url") or "",
                audit_date=today,
                note=err,
            ))
    return rows


def write_report(rows: list[AuditRow]) -> Path:
    out_dir = REPO_ROOT / "reports"
    out_dir.mkdir(exist_ok=True)
    path = out_dir / f"source_audit_{date.today().isoformat()}.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(AuditRow.__dataclass_fields__))
        w.writeheader()
        for r in rows:
            w.writerow(asdict(r))
    return path


def print_summary(rows: list[AuditRow]) -> None:
    print("\n" + "=" * 78)
    print(f"{'SOURCE':32} {'PATH':28} {'ROBOTS':10} ALLOWED")
    print("-" * 78)
    for r in rows:
        print(f"{r.source[:31]:32} {r.path[:27]:28} {r.robots_verdict:10} {r.allowed}")
    print("=" * 78)
    print("Reminder: 'allowed' only means robots.txt permits it. "
          "Status 'excluded_tos' sources are NOT collected regardless.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(REPO_ROOT / "config" / "sources.yaml"))
    args = ap.parse_args()
    rows = audit(Path(args.config))
    report = write_report(rows)
    print_summary(rows)
    print(f"\nSaved: {report.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
