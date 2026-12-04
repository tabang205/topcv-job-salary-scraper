#!/usr/bin/env python3
"""Standalone & Apify-compatible entrypoint for TopCV Vietnam Job & Salary Scraper."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.parser import extract_job_cards


def fetch_topcv_search_html(keyword: str, page: int = 1, timeout_s: int = 12) -> str:
    slug = urllib.parse.quote(keyword.strip().lower().replace(" ", "-"))
    url = f"https://www.topcv.vn/tim-viec-lam-{slug}?page={page}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return resp.read().decode("utf-8", errors="replace")


def run_scraper(keyword: str, max_items: int = 25) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    seen_ids: set[str] = set()
    page = 1
    while len(results) < max_items and page <= 5:
        html_text = fetch_topcv_search_html(keyword=keyword, page=page)
        cards = extract_job_cards(html_text)
        if not cards:
            break
        for card in cards:
            jid = str(card.get("job_id") or card.get("url") or "")
            if jid and jid in seen_ids:
                continue
            if jid:
                seen_ids.add(jid)
            results.append(card)
            if len(results) >= max_items:
                break
        page += 1
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="TopCV Vietnam Job & Salary Scraper")
    parser.add_argument("--keyword", default="python")
    parser.add_argument("--max-items", type=int, default=20)
    args = parser.parse_args()

    jobs = run_scraper(keyword=args.keyword, max_items=args.max_items)
    print(json.dumps(jobs, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
