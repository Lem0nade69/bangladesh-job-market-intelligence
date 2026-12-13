"""Offline tests for Phase 1 code (no network needed). Run: pytest -q"""

import pandas as pd

from src.collection.schema import COLUMNS, empty_frame, validate
from src.collection.source_audit import build_parser, classify_status

UA = "BDJobMarketResearch/0.1"

SAMPLE_ROBOTS = """
User-agent: *
Disallow: /private/
Disallow: /mybdjobs/
Crawl-delay: 5
"""


def test_status_classification():
    assert classify_status(200) == "parsed"
    assert classify_status(404) == "missing"
    assert classify_status(403) == "refused"
    assert classify_status(503) == "unreachable"
    assert classify_status(None) == "unreachable"


def test_robots_rules_and_delay():
    rp = build_parser(SAMPLE_ROBOTS, "parsed")
    assert rp.can_fetch(UA, "https://example.com/h/jobs")
    assert not rp.can_fetch(UA, "https://example.com/private/x")
    assert rp.crawl_delay(UA) == 5


def test_missing_robots_allows_refused_blocks():
    assert build_parser(None, "missing").can_fetch(UA, "https://example.com/a")
    assert not build_parser(None, "refused").can_fetch(UA, "https://example.com/a")
    assert not build_parser(None, "unreachable").can_fetch(UA, "https://example.com/a")


def _good_row():
    row = {c: None for c in COLUMNS}
    row.update({
        "Job_ID": "BDJ_1", "Source_Job_ID": "1", "Source_Website": "bdjobs.com",
        "Original_Job_URL": "https://bdjobs.com/h/details/1",
        "Collection_Date": "2026-11-26", "Collection_Method": "manual",
        "Snapshot_ID": "2026-W48", "Content_Hash": "abc", "Job_Title": "Data Analyst",
        "Minimum_Salary": 30000, "Maximum_Salary": 45000,
    })
    return row


def test_schema_valid_row_passes():
    assert validate(pd.DataFrame([_good_row()])) == []


def test_schema_catches_problems():
    bad = _good_row()
    bad.update({"Original_Job_URL": "bdjobs.com/1", "Minimum_Salary": 50000,
                "Job_Title": ""})
    problems = validate(pd.DataFrame([bad, _good_row()]))
    text = " ".join(problems)
    assert "Job_Title" in text
    assert "non-http" in text
    assert "Minimum_Salary > Maximum_Salary" in text
    assert "repeated" in text   # same Job_ID + Snapshot_ID twice


def test_empty_frame_has_all_columns():
    assert list(empty_frame().columns) == list(COLUMNS)
