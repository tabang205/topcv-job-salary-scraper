#!/usr/bin/env python3
"""TopCV Vietnam job listing and salary normalizer."""

from __future__ import annotations

import html
from html.parser import HTMLParser
import re
from typing import Any

_VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)


def _clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def _parse_amount(num_str: str, multiplier: int) -> int:
    if "," in num_str and "." not in num_str:
        if re.fullmatch(r"\d{1,3}(?:,\d{3})+", num_str):
            return int(num_str.replace(",", "")) * multiplier
        return int(round(float(num_str.replace(",", ".")) * multiplier))
    if "." in num_str and "," not in num_str:
        if multiplier == 1 and re.fullmatch(r"\d{1,3}(?:\.\d{3})+", num_str):
            return int(num_str.replace(".", ""))
        return int(round(float(num_str) * multiplier))
    return int(round(float(num_str.replace(",", "")) * multiplier))


def parse_salary_band(raw_salary: str) -> dict[str, Any]:
    """Normalize Vietnamese/USD salary strings into min, max, and currency."""
    text = _clean_text(raw_salary)
    lowered = text.lower()
    if not text or any(
        token in lowered for token in ("thoả thuận", "thỏa thuận", "negotiable", "thương lượng")
    ):
        return {"min": None, "max": None, "currency": "NEGOTIABLE", "raw": text}

    if "usd" in lowered or "$" in lowered:
        currency = "USD"
        multiplier = 1
    elif "triệu" in lowered or re.search(r"\d\s*tr\b", lowered):
        currency = "VND"
        multiplier = 1_000_000
    elif "vnd" in lowered or "vnđ" in lowered or "đ" in lowered:
        currency = "VND"
        multiplier = 1
    else:
        return {"min": None, "max": None, "currency": "UNKNOWN", "raw": text}

    raw_nums = re.findall(r"\d+(?:[.,]\d+)*", text)
    values = [_parse_amount(n, multiplier) for n in raw_nums]
    if not values:
        return {"min": None, "max": None, "currency": currency, "raw": text}

    if len(values) >= 2:
        min_val: int | None = values[0]
        max_val: int | None = values[1]
    elif any(token in lowered for token in ("tới", "đến", "up to", "dưới", "max")):
        min_val = None
        max_val = values[0]
    elif any(token in lowered for token in ("từ", "trên", "from", "+")):
        min_val = values[0]
        max_val = None
    else:
        min_val = values[0]
        max_val = values[0]

    return {"min": min_val, "max": max_val, "currency": currency, "raw": text}


class _TopCVCardParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[dict[str, Any]] = []
        self._seen: set[str] = set()
        self._card_stack: list[str] = []
        self._field_stack: list[str | None] = []
        self._current: dict[str, str] = {}
        self._buffers: dict[str, list[str]] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        classes = set((attr_map.get("class") or "").split())

        if not self._card_stack:
            if tag == "div" and "job-item-search-result" in classes:
                self._card_stack = [tag]
                self._field_stack = [None]
                self._current = {
                    "job_id": (attr_map.get("data-job-id") or "").strip(),
                    "url": "",
                }
                self._buffers = {"title": [], "company": [], "location": [], "salary_raw": []}
            return

        field = self._field_stack[-1]
        if tag == "h3" and "title" in classes:
            field = "title"
        elif tag == "a" and field == "title" and not self._current["url"]:
            self._current["url"] = (attr_map.get("href") or "").strip()
        elif "company-name" in classes:
            field = "company"
        elif "salary" in classes:
            field = "salary_raw"
        elif "address" in classes:
            field = "location"

        if tag not in _VOID_TAGS:
            self._card_stack.append(tag)
            self._field_stack.append(field)

    def handle_data(self, data: str) -> None:
        if self._card_stack:
            field = self._field_stack[-1]
            if field in self._buffers:
                self._buffers[field].append(data)

    def handle_endtag(self, tag: str) -> None:
        if not self._card_stack or tag in _VOID_TAGS:
            return
        if tag in self._card_stack:
            while self._card_stack:
                popped = self._card_stack.pop()
                self._field_stack.pop()
                if popped == tag:
                    break
        if not self._card_stack:
            self._finalize_card()

    def _finalize_card(self) -> None:
        url = self._current["url"]
        job_id = self._current["job_id"]
        if not job_id and url:
            match = re.search(r"/(\d+)\.html", url)
            if match:
                job_id = match.group(1)

        title = _clean_text("".join(self._buffers["title"]))
        company = _clean_text("".join(self._buffers["company"]))
        location = _clean_text("".join(self._buffers["location"]))
        salary_raw = _clean_text("".join(self._buffers["salary_raw"]))

        dedup_key = job_id or url or f"{title}|{company}"
        if not dedup_key or dedup_key in self._seen:
            return
        self._seen.add(dedup_key)
        self.cards.append(
            {
                "job_id": job_id,
                "title": title,
                "company": company,
                "location": location,
                "url": url,
                "salary": parse_salary_band(salary_raw),
            }
        )


def extract_job_cards(html_text: str) -> list[dict[str, Any]]:
    """Extract deduplicated job cards from TopCV search HTML."""
    parser = _TopCVCardParser()
    parser.feed(html_text)
    parser.close()
    return parser.cards
