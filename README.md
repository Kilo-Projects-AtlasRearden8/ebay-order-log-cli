# eBay Order Log (`ebaylog`)

A small, friendly command-line tool for eBay resellers who want to keep track of what they sold, when it shipped, when the return window closes, and what they actually kept after fees — without leaning on memory or digging through the eBay app.

If you've ever sold something on eBay, only to realize too late that the buyer's return window had already passed (or you weren't sure when it passed), this tool is for you. It keeps a simple local record of each order, figures out the return deadline automatically, flags anything coming up soon — and anything already overdue — and lets you export everything to CSV for your bookkeeping.

No API keys. No accounts. No internet required. Your order data stays in a JSON file on your own computer.

Built by Dylan Asdale / Asdale Dynamics, LLC — plain-spoken tools for small sellers, written like a friend would explain them.

## Usage

You only need Python 3. Run from this folder:

```bash
# Record a new order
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

# See all your orders with deadlines, days left, and net profit
python3 ebaylog.py list

# See returns coming up soon (next 7 days) and any already overdue
python3 ebaylog.py due --days 7

# Export every order to a CSV file for your spreadsheet or bookkeeping
python3 ebaylog.py export --out orders.csv

# Figure out net profit for a single sale
python3 ebaylog.py fee --price 240.00 --shipping-cost 12.50 --fees 15.30

# Remove an order you entered by mistake
python3 ebaylog.py remove --id 1
```

### Commands at a glance

| Command | What it does |
|---------|--------------|
| `add` | Record a new order: item, title, sale/ship/delivery dates, price, shipping cost, fees, return window |
| `list` | Show every order with its return deadline, days left, and net profit |
| `due` | Show returns due soon and any already past their window |
| `export` | Write all orders to a CSV file |
| `fee` | Print sale price, shipping cost, fees, and net profit |
| `remove` | Delete an order by its id |

### Where your data lives

Orders are stored in `~/.ebay-order-log/orders.json` on your machine. That's it — nothing goes online.

To keep the data somewhere else (for example, inside a project folder), set the `EBAY_ORDER_LOG_DIR` environment variable:

```bash
export EBAY_ORDER_LOG_DIR=./data
python3 ebaylog.py add --item book --title "AI Manual" --sold 2026-11-01 --price 20.00
```

### How dates and fees work

- Return deadline = delivery date + return window (default 30 days)
- Days left = days until that deadline (a negative number means the window already closed)
- Net profit = sale price − shipping cost − eBay fees
- Fee rate = fees ÷ sale price, shown as a percentage

## Tests

Automated tests cover the date math (return deadlines, days left) and the fee math (net profit, fee percentage), plus the CLI commands. They run entirely offline:

```bash
python3 -m pytest
```

## Data format

Each order is stored as a JSON object:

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

## License

MIT License. Copyright (c) 2026 Asdale Dynamics, LLC.

Made by Dylan Asdale and Asdale Dynamics, LLC — beginner-friendly AI education, small-business tools, and local-first software you can actually use.
