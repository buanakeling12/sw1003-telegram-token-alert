"""Core alert logic: pure functions, unit-tested without network."""
from __future__ import annotations

MCAP_MILESTONES = [10_000, 50_000, 100_000, 250_000, 500_000, 1_000_000,
                   5_000_000, 10_000_000, 50_000_000, 100_000_000, 500_000_000, 1_000_000_000]

def pct_change(old: float, new: float) -> float:
    if not old:
        return 0.0
    return (new - old) / old * 100.0

def crossed_milestones(old: float, new: float) -> list[int]:
    if old is None or new is None:
        return []
    lo, hi = min(old, new), max(old, new)
    return [m for m in MCAP_MILESTONES if lo < m <= hi]

def fmt_usd(v: float | None) -> str:
    if v is None:
        return "n/a"
    if abs(v) >= 1_000_000:
        return f"${v/1_000_000:,.2f}M"
    if abs(v) >= 1_000:
        return f"${v/1_000:,.1f}K"
    if abs(v) >= 1:
        return f"${v:,.4f}"
    return f"${v:.8f}".rstrip("0")

def evaluate_token(prev: dict | None, cur: dict, cfg: dict) -> list[str]:
    """Return alert messages for one token snapshot vs previous."""
    alerts: list[str] = []
    if not prev:
        return alerts
    sym = cur.get("symbol", "?")
    price, pprice = cur.get("price_usd"), prev.get("price_usd")
    if price and pprice:
        chg = pct_change(pprice, price)
        if abs(chg) >= cfg.get("price_pct", 10.0):
            arrow = "📈" if chg > 0 else "📉"
            alerts.append(f"{arrow} {sym} price {chg:+.1f}% → {fmt_usd(price)}")
    for m in crossed_milestones(prev.get("market_cap"), cur.get("market_cap")):
        direction = "crossed above" if (cur.get("market_cap") or 0) > (prev.get("market_cap") or 0) else "dropped below"
        alerts.append(f"🏆 {sym} market cap {direction} {fmt_usd(m)} (now {fmt_usd(cur.get('market_cap'))})")
    vol, pvol = cur.get("volume_h1"), prev.get("volume_h1")
    if vol and pvol and pvol > 0:
        ratio = vol / pvol
        if ratio >= cfg.get("volume_spike_x", 3.0):
            alerts.append(f"🔊 {sym} 1h volume spike {ratio:.1f}x → {fmt_usd(vol)}")
    return alerts

def parse_command(text: str) -> tuple[str, list[str]]:
    parts = (text or "").strip().split()
    if not parts or not parts[0].startswith("/"):
        return "", []
    cmd = parts[0][1:].split("@")[0].lower()
    return cmd, parts[1:]

def is_solana_address(s: str) -> bool:
    import re
    return bool(re.fullmatch(r"[1-9A-HJ-NP-Za-km-z]{32,44}", s or ""))
