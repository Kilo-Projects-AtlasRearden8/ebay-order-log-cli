# STATUS — eBay Order Log CLI

## What was built

A small, local-first Python CLI (`ebaylog.py`) for eBay resellers to track orders, shipping dates, return deadlines, and fees.

Features:
- `add` — record an order (item, title, sale/ship/delivery dates, price, shipping cost, fees, return window, buyer, status, notes)
- `list` — print all orders with return deadline, days left, and net profit
- `due` — list orders whose return window closes within N days
- `export` — write all orders to CSV
- `fee` — compute net profit and fee percentage for a sale
- Local JSON storage (`~/.ebay-order-log/orders.json`, overridable via `EBAY_ORDER_LOG_DIR`)
- No API keys, no network, works offline
- Automated tests for date and fee math (`tests/test_ebaylog.py`)

Files:
- `ebaylog.py` — CLI and storage
- `tests/test_ebaylog.py` — 15 tests (date math, fee math, CLI behavior)
- `README.md` — usage instructions with copy-paste commands
- `LICENSE` — MIT, Copyright (c) 2026 Asdale Dynamics, LLC
- `idea.md` — idea record (VERDICT: BUILD)
- `STATUS.md` — this file

## How to run it

```bash
# Add an order
python3 ebaylog.py add --item "camera lens" --title "Nikon 50mm f/1.8" \
  --sold 2026-11-01 --shipped 2026-11-02 --delivered 2026-11-04 \
  --price 240.00 --shipping-cost 12.50 --fees 15.30 --return-days 30

# List orders
python3 ebaylog.py list

# Orders near return deadline
python3 ebaylog.py due --days 7

# Export to CSV
python3 ebaylog.py export --out orders.csv

# Run tests
python3 -m pytest
```

## Verification results

- `python3 -m pytest`: 15 passed (date math, fee math, CLI add/list/due/export/fee against a temp data dir)
- Manual smoke test: `add`, `list`, `due`, `fee`, `export` all run correctly; CSV written with correct rows and header
- No API keys, secrets, or personal data in any file
- No `.github/workflows` present

## Known gaps

- No `edit` or `delete` command yet (orders can only be added or removed by editing the JSON file directly)
- Single-user local file store; no concurrency locking
- Return deadline uses a fixed window per order (default 30 days); no per-category defaults
- CSV export is a snapshot; no append mode
