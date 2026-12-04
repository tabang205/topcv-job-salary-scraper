# topcv-job-salary-scraper

Extracts job listings from TopCV Vietnam and normalizes VND and USD salary strings (`15 - 25 triệu`, `Tới 2,000 USD`, `Thoả thuận`) into structured numeric `min`, `max`, and `currency` fields.

## Run locally

```bash
python src/main.py --keyword python --max-items 20
```

## Pricing (Apify Store)

Configured for `PAY_PER_EVENT` (`job-scraped` at `$0.004` per listing) in `.actor/pay_per_event.json`.
