#!/usr/bin/env python3
"""Apify Actor & standalone CLI entrypoint for TopCV Vietnam Job & Salary Scraper."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import urllib.parse
from pathlib import Path
from typing import Any

from curl_cffi import requests as cf_requests

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.parser import extract_job_cards


def fetch_topcv_search_html(keyword: str, page: int = 1, timeout_s: int = 15) -> str:
    slug = urllib.parse.quote(keyword.strip().lower().replace(" ", "-"))
    url = f"https://www.topcv.vn/tim-viec-lam-{slug}?page={page}"
    resp = cf_requests.get(
        url,
        impersonate="chrome",
        timeout=timeout_s,
        headers={"Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8"},
    )
    resp.raise_for_status()
    return resp.text


def run_scraper(keyword: str, max_items: int = 25) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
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


async def run_apify_actor() -> None:
    from apify import Actor

    async with Actor:
        actor_input = await Actor.get_input() or {}
        keyword = str(actor_input.get("keyword") or "python")
        max_items = int(actor_input.get("maxItems") or 50)
        jobs = run_scraper(keyword=keyword, max_items=max_items)
        if jobs:
            await Actor.push_data(jobs)
            await Actor.charge(event_name="job-scraped", count=len(jobs))
        Actor.log.info(f"Scraped {len(jobs)} TopCV jobs for keyword={keyword!r}")


def main() -> None:
    if len(sys.argv) > 1:
        parser = argparse.ArgumentParser(description="TopCV Vietnam Job & Salary Scraper")
        parser.add_argument("--keyword", default="python")
        parser.add_argument("--max-items", type=int, default=20)
        args = parser.parse_args()
        print(json.dumps(run_scraper(keyword=args.keyword, max_items=args.max_items), indent=2, ensure_ascii=False))
        return
    asyncio.run(run_apify_actor())


if __name__ == "__main__":
    main()
