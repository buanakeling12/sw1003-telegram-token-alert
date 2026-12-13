#!/usr/bin/env python3
"""Solana Telegram Token Alert Bot — SW-1003.

Stdlib only. Long-polling Telegram Bot API + DexScreener + Solana RPC.
Commands: /start /help /watch <mint> /unwatch <mint> /list /price <mint>
          /wallet <address> /unwallet <address> /thresholds [price_pct] [vol_x]
"""
from __future__ import annotations
import json, os, sys, time, urllib.request, urllib.error

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bot.alerts import evaluate_token, parse_command, is_solana_address, fmt_usd
from bot.sources import fetch_token, fetch_wallet_signatures
from bot.store import Store

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
POLL_INTERVAL = int(os.environ.get("POLL_INTERVAL_SECONDS", "60"))
RPC_URL = os.environ.get("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
STATE_PATH = os.environ.get("STATE_PATH", "state.json")

HELP = """👋 Solana Token Alert Bot
/watch <mint> — add token by contract address
/unwatch <mint> — remove token
/list — your watchlist + wallets
/price <mint> — current price / mcap / volume
/wallet <address> — watch a public wallet's transactions
/unwallet <address> — stop watching wallet
/thresholds [price%] [volume x] — view/set alert thresholds
Alerts: price movement, market-cap milestones, volume spikes, wallet txs."""

def tg(method: str, payload: dict):
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/{method}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=35) as r:
        return json.loads(r.read().decode())

def send(chat_id, text):
    try:
        tg("sendMessage", {"chat_id": chat_id, "text": text, "disable_web_page_preview": True})
    except Exception as e:  # never crash the loop on one chat
        print(f"send failed {chat_id}: {e}", flush=True)

def handle(store: Store, chat_id: str, text: str):
    cmd, args = parse_command(text)
    chat = store.chat(chat_id)
    if cmd in ("start", "help"):
        send(chat_id, HELP)
    elif cmd == "watch" and args and is_solana_address(args[0]):
        snap = fetch_token(args[0])
        if not snap:
            send(chat_id, "⚠️ Token not found on DexScreener (Solana). Check the mint address.")
            return
        chat["tokens"][args[0]] = snap
        store.save()
        send(chat_id, f"✅ Watching {snap['symbol']} ({snap['name']})\nPrice {fmt_usd(snap['price_usd'])} · MCap {fmt_usd(snap['market_cap'])}")
    elif cmd == "unwatch" and args:
        chat["tokens"].pop(args[0], None); store.save(); send(chat_id, "🗑 Removed.")
    elif cmd == "list":
        lines = [f"• {s['symbol']} {fmt_usd(s['price_usd'])} mcap {fmt_usd(s['market_cap'])}\n  {a}"
                 for a, s in chat["tokens"].items()]
        lines += [f"👛 wallet {w}" for w in chat["wallets"]]
        send(chat_id, "\n".join(lines) or "Watchlist empty. /watch <mint>")
    elif cmd == "price" and args and is_solana_address(args[0]):
        s = fetch_token(args[0])
        send(chat_id, "⚠️ Not found." if not s else
             f"{s['symbol']} {fmt_usd(s['price_usd'])}\nMCap {fmt_usd(s['market_cap'])} · Liq {fmt_usd(s['liquidity_usd'])}\n"
             f"Vol 1h {fmt_usd(s['volume_h1'])} · 24h {fmt_usd(s['volume_h24'])}\n"
             f"Change 1h {s['change_h1']}% · 24h {s['change_h24']}%\n{s['url'] or ''}")
    elif cmd == "wallet" and args and is_solana_address(args[0]):
        sigs = fetch_wallet_signatures(args[0], RPC_URL, 1)
        chat["wallets"][args[0]] = sigs[0]["signature"] if sigs else None
        store.save(); send(chat_id, f"👛 Watching wallet {args[0]}")
    elif cmd == "unwallet" and args:
        chat["wallets"].pop(args[0], None); store.save(); send(chat_id, "🗑 Wallet removed.")
    elif cmd == "thresholds":
        if len(args) >= 1:
            try: chat["cfg"]["price_pct"] = float(args[0])
            except ValueError: pass
        if len(args) >= 2:
            try: chat["cfg"]["volume_spike_x"] = float(args[1])
            except ValueError: pass
        store.save()
        send(chat_id, f"Price alert ≥ {chat['cfg']['price_pct']}% · Volume spike ≥ {chat['cfg']['volume_spike_x']}x")
    elif cmd:
        send(chat_id, "Unknown command. /help")

def poll_alerts(store: Store):
    for chat_id, chat in list(store.data["chats"].items()):
        for addr, prev in list(chat["tokens"].items()):
            cur = fetch_token(addr)
            if not cur:
                continue
            for msg in evaluate_token(prev, cur, chat["cfg"]):
                send(chat_id, msg + (f"\n{cur['url']}" if cur.get("url") else ""))
            chat["tokens"][addr] = cur
        for wallet, last_sig in list(chat["wallets"].items()):
            sigs = fetch_wallet_signatures(wallet, RPC_URL, 5)
            new = []
            for s in sigs:
                if s["signature"] == last_sig:
                    break
                new.append(s)
            if sigs:
                chat["wallets"][wallet] = sigs[0]["signature"]
            for s in reversed(new[:3]):
                send(chat_id, f"👛 Wallet {wallet[:6]}… tx\nhttps://solscan.io/tx/{s['signature']}")
    store.save()

def main():
    if not TOKEN:
        print("TELEGRAM_BOT_TOKEN missing — copy .env.example to .env"); return 1
    store = Store(STATE_PATH)
    offset, last_poll = 0, 0.0
    print("bot running", flush=True)
    while True:
        try:
            resp = tg("getUpdates", {"offset": offset, "timeout": 25})
            for u in resp.get("result", []):
                offset = u["update_id"] + 1
                msg = u.get("message") or {}
                if msg.get("text"):
                    handle(store, str(msg["chat"]["id"]), msg["text"])
            if time.time() - last_poll >= POLL_INTERVAL:
                last_poll = time.time()
                poll_alerts(store)
        except Exception as e:
            print(f"loop error: {e}", flush=True)
            time.sleep(5)

if __name__ == "__main__":
    raise SystemExit(main())
