"""Tests for ebaylog: date math, fee math, and CLI behavior."""

from __future__ import annotations

import datetime

import pytest

import ebaylog
from ebaylog import (
    days_until_deadline,
    fee_rate,
    format_date,
    is_return_open,
    net_profit,
    parse_date,
    return_deadline,
)


# ---------------------------------------------------------------------------
# Date math
# ---------------------------------------------------------------------------

def test_parse_date_and_format_date_roundtrip():
    d = parse_date("2026-11-04")
    assert d == datetime.date(2026, 11, 4)
    assert format_date(d) == "2026-11-04"


def test_parse_date_rejects_bad_format():
    with pytest.raises(ValueError):
        parse_date("11/04/2026")


def test_return_deadline_adds_window_days():
    delivery = parse_date("2026-11-04")
    assert return_deadline(delivery, 30) == datetime.date(2026, 12, 4)


def test_return_deadline_custom_window():
    delivery = parse_date("2026-11-04")
    assert return_deadline(delivery, 60) == datetime.date(2027, 1, 3)


def test_days_until_deadline_before_and_after():
    delivery = parse_date("2026-11-04")
    today = parse_date("2026-11-10")
    assert days_until_deadline(delivery, 30, today) == 24
    today = parse_date("2026-12-05")
    assert days_until_deadline(delivery, 30, today) == -1


def test_is_return_open():
    delivery = parse_date("2026-11-04")
    assert is_return_open(delivery, 30, parse_date("2026-12-04")) is True
    assert is_return_open(delivery, 30, parse_date("2026-12-05")) is False


# ---------------------------------------------------------------------------
# Fee math
# ---------------------------------------------------------------------------

def test_net_profit_subtracts_shipping_and_fees():
    assert net_profit(240.00, 12.50, 15.30) == 212.20


def test_net_profit_rounds_to_cents():
    assert net_profit(100.01, 1.00, 1.00) == 98.01


def test_net_profit_can_be_negative():
    assert net_profit(5.00, 4.00, 2.00) == -1.00


def test_fee_rate_percentage():
    assert fee_rate(240.00, 36.00) == 15.0
    assert fee_rate(100.00, 12.50) == 12.5


def test_fee_rate_zero_price():
    assert fee_rate(0.00, 5.00) == 0.0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _run(argv, tmp_path):
    import os
    old = os.environ.get("EBAY_ORDER_LOG_DIR")
    os.environ["EBAY_ORDER_LOG_DIR"] = str(tmp_path)
    try:
        return ebaylog.main(argv)
    finally:
        if old is None:
            os.environ.pop("EBAY_ORDER_LOG_DIR", None)
        else:
            os.environ["EBAY_ORDER_LOG_DIR"] = old


def test_cli_add_and_list(tmp_path):
    rc = _run(["add", "--item", "camera lens", "--title", "Nikon 50mm f/1.8",
               "--sold", "2026-11-01", "--shipped", "2026-11-02",
               "--delivered", "2026-11-04", "--price", "240.00",
               "--shipping-cost", "12.50", "--fees", "15.30",
               "--return-days", "30"], tmp_path)
    assert rc == 0
    rc = _run(["list"], tmp_path)
    assert rc == 0


def test_cli_due_flags_near_deadline(tmp_path):
    _run(["add", "--item", "book", "--title", "The Massive AI Manual",
          "--sold", "2026-11-01", "--delivered", "2026-11-04",
          "--price", "20.00", "--return-days", "30"], tmp_path)
    rc = _run(["due", "--days", "40"], tmp_path)
    assert rc == 0


def test_cli_export_writes_csv(tmp_path):
    _run(["add", "--item", "book", "--title", "AI Manual",
          "--sold", "2026-11-01", "--delivered", "2026-11-04",
          "--price", "20.00", "--fees", "2.00"], tmp_path)
    out = tmp_path / "orders.csv"
    rc = _run(["export", "--out", str(out)], tmp_path)
    assert rc == 0
    assert out.exists()
    text = out.read_text()
    assert "AI Manual" in text
    assert "net_profit" in text


def test_cli_fee_command(tmp_path, capsys):
    rc = _run(["fee", "--price", "240.00", "--shipping-cost", "12.50", "--fees", "15.30"], tmp_path)
    assert rc == 0
    out = capsys.readouterr().out
    assert "212.20" in out


def test_cli_due_shows_overdue(tmp_path):
    # Delivered long ago so the return window is already closed.
    _run(["add", "--item", "book", "--title", "Old Manual",
          "--sold", "2026-09-01", "--delivered", "2026-09-05",
          "--price", "20.00", "--return-days", "30"], tmp_path)
    rc = _run(["due", "--days", "40"], tmp_path)
    assert rc == 0


def test_cli_remove(tmp_path):
    _run(["add", "--item", "book", "--title", "To Remove",
          "--sold", "2026-11-01", "--delivered", "2026-11-04",
          "--price", "20.00", "--return-days", "30"], tmp_path)
    # order id will be 1
    rc = _run(["remove", "--id", "1"], tmp_path)
    assert rc == 0
    rc = _run(["remove", "--id", "999"], tmp_path)
    assert rc == 1
