"""Data sources: DexScreener (free, no key) + Solana public RPC."""
from __future__ import annotations
import json, urllib.request, urllib.error

UA = {"User-Agent": "solana-tg-alerts/1.0"}

def _get_json(url: str, timeout: int = 15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

def fetch_token(address: str) -> dict | None:
    """Best-liquidity Solana pair for a mint, normalized. None if not found."""
    try:
        data = _get_json(f"https://api.dexscreener.com/tokens/v1/solana/{address}")
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None
    pairs = [p for p in (data or []) if p.get("chainId") == "solana"]
    if not pairs:
        return None
    p = max(pairs, key=lambda x: (x.get("liquidity") or {}).get("usd") or 0)
    base = p.get("baseToken") or {}
    return {
        "address": address,
        "symbol": base.get("symbol", "?"),
        "name": base.get("name", ""),
        "price_usd": float(p["priceUsd"]) if p.get("priceUsd") else None,
        "market_cap": p.get("marketCap") or p.get("fdv"),
        "volume_h1": (p.get("volume") or {}).get("h1"),
        "volume_h24": (p.get("volume") or {}).get("h24"),
        "liquidity_usd": (p.get("liquidity") or {}).get("usd"),
        "change_h1": (p.get("priceChange") or {}).get("h1"),
        "change_h24": (p.get("priceChange") or {}).get("h24"),
        "url": p.get("url"),
    }

def fetch_wallet_signatures(wallet: str, rpc_url: str, limit: int = 5) -> list[dict]:
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "getSignaturesForAddress",
                          "params": [wallet, {"limit": limit}]}).encode()
    req = urllib.request.Request(rpc_url, data=payload,
                                 headers={**UA, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode()).get("result") or []
    except (urllib.error.URLError, TimeoutError, ValueError):
        return []
