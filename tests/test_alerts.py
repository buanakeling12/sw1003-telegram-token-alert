import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bot.alerts import pct_change, crossed_milestones, evaluate_token, parse_command, is_solana_address, fmt_usd

CFG = {"price_pct": 10.0, "volume_spike_x": 3.0}
BASE = {"symbol": "SOL", "price_usd": 100.0, "market_cap": 900_000, "volume_h1": 1000}

def test_pct():
    assert pct_change(100, 110) == 10.0 and pct_change(0, 5) == 0.0

def test_milestones():
    assert crossed_milestones(900_000, 1_100_000) == [1_000_000]
    assert crossed_milestones(1_100_000, 900_000) == [1_000_000]
    assert crossed_milestones(100, 200) == []

def test_price_alert():
    cur = {**BASE, "price_usd": 115.0}
    assert any("price" in a for a in evaluate_token(BASE, cur, CFG))
    cur2 = {**BASE, "price_usd": 105.0}
    assert evaluate_token(BASE, cur2, CFG) == []

def test_mcap_and_volume_alerts():
    cur = {**BASE, "market_cap": 1_200_000, "volume_h1": 4000}
    alerts = evaluate_token(BASE, cur, CFG)
    assert any("market cap" in a for a in alerts)
    assert any("volume spike" in a for a in alerts)

def test_no_prev_no_alert():
    assert evaluate_token(None, BASE, CFG) == []

def test_parse_and_address():
    assert parse_command("/watch ABC") == ("watch", ["ABC"])
    assert parse_command("/list@MyBot") == ("list", [])
    assert parse_command("hello") == ("", [])
    assert is_solana_address("So11111111111111111111111111111111111111112")
    assert not is_solana_address("0x1234")

def test_fmt():
    assert fmt_usd(1_500_000) == "$1.50M"
    assert fmt_usd(None) == "n/a"
