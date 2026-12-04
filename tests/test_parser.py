#!/usr/bin/env python3
"""Unit tests for TopCV job & salary parser."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.parser import extract_job_cards, parse_salary_band


def test_parse_salary_band_vnd_and_usd() -> None:
    s1 = parse_salary_band("15 - 25 triệu")
    assert s1["min"] == 15_000_000
    assert s1["max"] == 25_000_000
    assert s1["currency"] == "VND"

    s2 = parse_salary_band("Tới 2,000 USD")
    assert s2["min"] is None
    assert s2["max"] == 2000
    assert s2["currency"] == "USD"

    s3 = parse_salary_band("Thoả thuận")
    assert s3["min"] is None
    assert s3["max"] is None
    assert s3["currency"] == "NEGOTIABLE"


def test_extract_job_cards_deduplicates() -> None:
    sample_html = """
    <div class="job-item-search-result" data-job-id="101">
      <h3 class="title"><a href="https://www.topcv.vn/viec-lam/python-dev/101.html">Python Backend Engineer</a></h3>
      <a class="company-name">Acme Tech VN</a>
      <label class="salary">15 - 25 triệu</label>
      <label class="address">Hà Nội</label>
    </div>
    <div class="job-item-search-result" data-job-id="101">
      <h3 class="title"><a href="https://www.topcv.vn/viec-lam/python-dev/101.html">Python Backend Engineer</a></h3>
      <a class="company-name">Acme Tech VN</a>
      <label class="salary">15 - 25 triệu</label>
      <label class="address">Hà Nội</label>
    </div>
    <div class="job-item-search-result" data-job-id="102">
      <h3 class="title"><a href="https://www.topcv.vn/viec-lam/data-analyst/102.html">Data Analyst</a></h3>
      <a class="company-name">FinCorp</a>
      <label class="salary">Tới 2,000 USD</label>
      <label class="address">Hồ Chí Minh</label>
    </div>
    """
    cards = extract_job_cards(sample_html)
    assert len(cards) == 2
    assert cards[0]["job_id"] == "101"
    assert cards[0]["title"] == "Python Backend Engineer"
    assert cards[0]["company"] == "Acme Tech VN"
    assert cards[0]["location"] == "Hà Nội"
    assert cards[0]["salary"]["currency"] == "VND"
    assert cards[1]["job_id"] == "102"
    assert cards[1]["salary"]["max"] == 2000
