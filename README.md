# eBay Order Log (`ebaylog`)

A tiny, local-first command-line tool for eBay resellers who want to track orders, shipping dates, return deadlines, and fees without depending on the eBay app or memory. Orders are stored in a local JSON file, return deadlines are computed automatically, orders approaching their return window are flagged, and everything can be exported to CSV.

Built for small-time resellers — books, media, electronics, clothing — who ship a handful of orders per week and need a plain, offline record of what sold, when it shipped, and when the return window closes.

No API keys. No network. No accounts. Your data stays on your machine.

## Usage

Install nothing beyond Python 3. Run from this folder:

```bash
# Add a new order
python3 ebaylog.py add \
  --item "camera lens" \
  --title "Nikon 50mm f/1.8" \
  --sold 2026-11-01 \
  --shipped 2026-11-02 \
  --delivered 2026-11-04 \
  --price 240.00 \
  --shipping-cost 12.50 \
  --fees 15.30 \
  --return-days 30

# List all orders with return deadlines and net profit
python3 ebaylog.py list

# Show only orders near their return deadline (next 7 days)
python3 ebaylog.py due --days 7

# Export all orders to CSV (for spreadsheets or bookkeeping)
python3 ebaylog.py export --out orders.csv

# Compute net profit for a sale
python3 ebaylog.py fee --price 240.00 --shipping-cost 12.50 --fees 15.30
```

### Commands

| Command | What it does |
|---------|--------------|
| `add` | Record an order: item, title, sale/ship/delivery dates, price, shipping cost, fees, return window |
| `list` | Print all orders with deadlines, days left, and net profit |
| `due` | List orders whose return window closes within N days |
| `export` | Write all orders to a CSV file |
| `fee` | Print sale price, shipping cost, fees, and net profit |

### Where data lives

Orders are saved in `~/.ebay-order-log/orders.json`. To keep data somewhere else (for example inside a project folder), set `EBAY_ORDER_LOG_DIR`:

```bash
export EBAY_ORDER_LOG_DIR=./data
python3 ebaylog.py add --item book --title "AI Manual" --sold 2026-11-01 --price 20.00
```

## Tests

Automated tests cover date math (return deadlines, days left) and fee math (net profit, fee percentage). They run offline:

```bash
python3 -m pytest
```

## Data format

Each order is a JSON object:

```json
{
  "id": 1,
  "item": "camera lens",
  "title": "Nikon 50mm f/1.8",
  "sale_date": "2026-11-01",
  "ship_date": "2026-11-02",
  "delivery_date": "2026-11-04",
  "return_window_days": 30,
  "sale_price": 240.0,
  "shipping_cost": 12.5,
  "fees": 15.3,
  "buyer": "",
  "status": "sold",
  "notes": ""
}
```

Net profit is `sale_price - shipping_cost - fees`. The return deadline is `delivery_date + return_window_days`.

## License

MIT License. Copyright (c) 2026 Asdale Dynamics, LLC.

Built by Dylan Asdale / Asdale Dynamics, LLC — beginner-friendly AI education, small-business tools, and local-first software. Credit to Asdale Dynamics, LLC.
