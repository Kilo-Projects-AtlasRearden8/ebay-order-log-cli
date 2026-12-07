#!/usr/bin/env python3
"""ebaylog - local-first order log for eBay resellers.

Tracks orders, ship dates, return deadlines, and fees in a local JSON file
and exports CSV. No API keys, no network, works offline.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

DEFAULT_RETURN_WINDOW_DAYS = 30
DUE_SOON_DAYS = 7
DATE_FORMAT = "%Y-%m-%d"


# ---------------------------------------------------------------------------
# Domain helpers (date and fee math)
# ---------------------------------------------------------------------------

def parse_date(value: str) -> date:
    """Parse a YYYY-MM-DD string into a date."""
    return datetime.strptime(value, DATE_FORMAT).date()


def format_date(d: date) -> str:
    return d.strftime(DATE_FORMAT)


def return_deadline(delivery_date: date, return_window_days: int) -> date:
    """Date by which a buyer can open a return."""
    return delivery_date + timedelta(days=return_window_days)


def days_until_deadline(delivery_date: date, return_window_days: int, today: date) -> int:
    """Days left until the return deadline (negative if already past)."""
    return (return_deadline(delivery_date, return_window_days) - today).days


def is_return_open(delivery_date: date, return_window_days: int, today: date) -> bool:
    return days_until_deadline(delivery_date, return_window_days, today) >= 0


def net_profit(sale_price: float, shipping_cost: float, fees: float) -> float:
    """Money kept after the seller's shipping cost and eBay fees."""
    return round(sale_price - shipping_cost - fees, 2)


def fee_rate(sale_price: float, fees: float) -> float:
    """Fees as a percentage of the sale price."""
    if sale_price <= 0:
        return 0.0
    return round(fees / sale_price * 100, 2)


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------

class OrderStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.orders: list[dict[str, Any]] = self._load()

    def _load(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        try:
            with self.path.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (json.JSONDecodeError, OSError):
            return []
        if isinstance(data, list):
            return data
        return []

    def save(self) -> None:
        with self.path.open("w", encoding="utf-8") as fh:
            json.dump(self.orders, fh, indent=2)

    def add(self, order: dict[str, Any]) -> dict[str, Any]:
        order["id"] = (max((o.get("id", 0) for o in self.orders), default=0) + 1)
        order["created_at"] = datetime.now().isoformat(timespec="seconds")
        self.orders.append(order)
        self.save()
        return order

    def remove(self, order_id: int) -> bool:
        for i, order in enumerate(self.orders):
            if order.get("id") == order_id:
                del self.orders[i]
                self.save()
                return True
        return False

    def all(self) -> list[dict[str, Any]]:
        return list(self.orders)


def default_data_dir() -> Path:
    env = os.environ.get("EBAY_ORDER_LOG_DIR")
    if env:
        return Path(env)
    return Path.home() / ".ebay-order-log"


def store_for(data_dir: Path | None = None) -> OrderStore:
    directory = data_dir or default_data_dir()
    return OrderStore(directory / "orders.json")


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------

def new_order(
    item: str,
    title: str,
    sale_date: date,
    ship_date: date | None,
    delivery_date: date | None,
    sale_price: float,
    shipping_cost: float,
    fees: float,
    return_window_days: int,
    buyer: str = "",
    status: str = "sold",
    notes: str = "",
) -> dict[str, Any]:
    return {
        "item": item,
        "title": title,
        "sale_date": format_date(sale_date),
        "ship_date": format_date(ship_date) if ship_date else None,
        "delivery_date": format_date(delivery_date) if delivery_date else None,
        "return_window_days": int(return_window_days),
        "sale_price": round(float(sale_price), 2),
        "shipping_cost": round(float(shipping_cost), 2),
        "fees": round(float(fees), 2),
        "buyer": buyer,
        "status": status,
        "notes": notes,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def cmd_add(args: argparse.Namespace, store: OrderStore) -> int:
    sale_date = parse_date(args.sold)
    ship_date = parse_date(args.shipped) if args.shipped else None
    delivery_date = parse_date(args.delivered) if args.delivered else None
    order = new_order(
        item=args.item,
        title=args.title,
        sale_date=sale_date,
        ship_date=ship_date,
        delivery_date=delivery_date,
        sale_price=args.price,
        shipping_cost=args.shipping_cost,
        fees=args.fees,
        return_window_days=args.return_days,
        buyer=args.buyer,
        status=args.status,
        notes=args.notes,
    )
    store.add(order)
    print(f"Added order #{order['id']}: {order['title']}")
    return 0


def _order_row(order: dict[str, Any], today: date) -> dict[str, Any]:
    delivery = parse_date(order["delivery_date"]) if order.get("delivery_date") else None
    window = int(order.get("return_window_days", DEFAULT_RETURN_WINDOW_DAYS))
    deadline = format_date(return_deadline(delivery, window)) if delivery else None
    days_left = days_until_deadline(delivery, window, today) if delivery else None
    profit = net_profit(float(order["sale_price"]), float(order["shipping_cost"]), float(order["fees"]))
    return {
        "id": order.get("id"),
        "item": order.get("item", ""),
        "title": order.get("title", ""),
        "sale_date": order.get("sale_date", ""),
        "ship_date": order.get("ship_date") or "",
        "delivery_date": order.get("delivery_date") or "",
        "return_window_days": window,
        "return_deadline": deadline or "",
        "days_left": days_left if days_left is not None else "",
        "sale_price": order.get("sale_price", 0),
        "shipping_cost": order.get("shipping_cost", 0),
        "fees": order.get("fees", 0),
        "net_profit": profit,
        "status": order.get("status", ""),
        "buyer": order.get("buyer", ""),
    }


def cmd_list(args: argparse.Namespace, store: OrderStore) -> int:
    today = date.today()
    orders = store.all()
    if args.due_soon:
        orders = [o for o in orders if o.get("delivery_date") and 0 <= days_until_deadline(parse_date(o["delivery_date"]), int(o.get("return_window_days", DEFAULT_RETURN_WINDOW_DAYS)), today) <= DUE_SOON_DAYS]
    if not orders:
        print("No orders found.")
        return 0
    print(f"{'ID':<4} {'Item':<22} {'Deadline':<12} {'Left':<6} {'Price':<9} {'Fees':<8} {'Net':<9} {'Status'}")
    for o in orders:
        row = _order_row(o, today)
        print(f"{row['id']:<4} {str(row['item'])[:22]:<22} {row['return_deadline']:<12} {str(row['days_left']):<6} ${row['sale_price']:<8.2f} ${row['fees']:<7.2f} ${row['net_profit']:<8.2f} {row['status']}")
    return 0


def cmd_due(args: argparse.Namespace, store: OrderStore) -> int:
    today = date.today()
    orders = store.all()
    upcoming = []
    overdue = []
    for o in orders:
        if not o.get("delivery_date"):
            continue
        delivery = parse_date(o["delivery_date"])
        window = int(o.get("return_window_days", DEFAULT_RETURN_WINDOW_DAYS))
        left = days_until_deadline(delivery, window, today)
        if left < 0:
            overdue.append((o, left))
        elif left <= args.days:
            upcoming.append((o, left))
    overdue.sort(key=lambda pair: pair[1])
    upcoming.sort(key=lambda pair: pair[1])
    if not overdue and not upcoming:
        print(f"No returns due within the next {args.days} days, and none overdue.")
        return 0
    if overdue:
        print(f"OVERDUE return windows (as of {format_date(today)}):")
        for o, left in overdue:
            delivery = parse_date(o["delivery_date"])
            window = int(o.get("return_window_days", DEFAULT_RETURN_WINDOW_DAYS))
            deadline = format_date(return_deadline(delivery, window))
            print(f"  #{o.get('id')} {str(o.get('item',''))[:30]:<30} deadline {deadline} ({abs(left)} day{'s' if abs(left) != 1 else ''} overdue) ${float(o.get('sale_price', 0)):.2f}")
        print()
    if upcoming:
        print(f"Returns due within the next {args.days} days (as of {format_date(today)}):")
        for o, left in upcoming:
            delivery = parse_date(o["delivery_date"])
            window = int(o.get("return_window_days", DEFAULT_RETURN_WINDOW_DAYS))
            deadline = format_date(return_deadline(delivery, window))
            print(f"  #{o.get('id')} {str(o.get('item',''))[:30]:<30} deadline {deadline} ({left} day{'s' if left != 1 else ''} left) ${float(o.get('sale_price', 0)):.2f}")
    return 0


def cmd_export(args: argparse.Namespace, store: OrderStore) -> int:
    today = date.today()
    orders = [ _order_row(o, today) for o in store.all() ]
    fieldnames = [
        "id", "item", "title", "sale_date", "ship_date", "delivery_date",
        "return_window_days", "return_deadline", "days_left",
        "sale_price", "shipping_cost", "fees", "net_profit", "status", "buyer",
    ]
    out_path = Path(args.out)
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in orders:
            writer.writerow(row)
    print(f"Exported {len(orders)} orders to {out_path}")
    return 0


def cmd_fee(args: argparse.Namespace, store: OrderStore) -> int:
    profit = net_profit(args.price, args.shipping_cost, args.fees)
    rate = fee_rate(args.price, args.fees)
    print(f"Sale price:    ${args.price:.2f}")
    print(f"Shipping cost: ${args.shipping_cost:.2f}")
    print(f"eBay fees:     ${args.fees:.2f} ({rate:.1f}% of sale)")
    print(f"Net profit:    ${profit:.2f}")
    return 0


def cmd_remove(args: argparse.Namespace, store: OrderStore) -> int:
    if store.remove(args.id):
        print(f"Removed order #{args.id}.")
        return 0
    print(f"No order with id {args.id} found.")
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ebaylog", description="Local-first eBay order log for resellers.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Add a new order")
    p_add.add_argument("--item", required=True, help="Item/category (e.g. camera lens)")
    p_add.add_argument("--title", required=True, help="Listing title")
    p_add.add_argument("--sold", required=True, help="Sale date YYYY-MM-DD")
    p_add.add_argument("--shipped", help="Ship date YYYY-MM-DD")
    p_add.add_argument("--delivered", help="Delivery date YYYY-MM-DD")
    p_add.add_argument("--price", type=float, required=True, help="Sale price")
    p_add.add_argument("--shipping-cost", type=float, default=0.0, help="Seller shipping cost")
    p_add.add_argument("--fees", type=float, default=0.0, help="eBay fees")
    p_add.add_argument("--return-days", type=int, default=DEFAULT_RETURN_WINDOW_DAYS, help="Return window days")
    p_add.add_argument("--buyer", default="", help="Buyer username")
    p_add.add_argument("--status", default="sold", help="Order status")
    p_add.add_argument("--notes", default="", help="Notes")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="List orders")
    p_list.add_argument("--due-soon", action="store_true", help="Show only orders near return deadline")
    p_list.set_defaults(func=cmd_list)

    p_due = sub.add_parser("due", help="Show orders approaching return deadline")
    p_due.add_argument("--days", type=int, default=DUE_SOON_DAYS, help="Days ahead to check")
    p_due.set_defaults(func=cmd_due)

    p_export = sub.add_parser("export", help="Export orders to CSV")
    p_export.add_argument("--out", required=True, help="Output CSV path")
    p_export.set_defaults(func=cmd_export)

    p_fee = sub.add_parser("fee", help="Compute net profit for a sale")
    p_fee.add_argument("--price", type=float, required=True)
    p_fee.add_argument("--shipping-cost", type=float, default=0.0)
    p_fee.add_argument("--fees", type=float, default=0.0)
    p_fee.set_defaults(func=cmd_fee)

    p_remove = sub.add_parser("remove", help="Remove an order by id")
    p_remove.add_argument("--id", type=int, required=True, help="Order id to remove")
    p_remove.set_defaults(func=cmd_remove)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    store = store_for()
    return args.func(args, store)


if __name__ == "__main__":
    sys.exit(main())
