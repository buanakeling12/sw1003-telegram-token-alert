# Solana Telegram Token Alert Bot

Lightweight Python Telegram bot that monitors selected Solana tokens and
delivers customizable market and wallet alerts. **Stdlib only — zero
dependencies.** Data: DexScreener public API (no key) + Solana public RPC.

## Features
- Custom token watchlists by contract (mint) address, per chat
- Price movement alerts (configurable % threshold)
- Market-cap milestone alerts ($10K … $1B crossings, both directions)
- Trading-volume spike alerts (1h volume, configurable multiplier)
- Public wallet transaction notifications (Solana RPC `getSignaturesForAddress`)
- Simple Telegram commands; JSON state; per-chat thresholds
- Error handling: one failing chat/API call never crashes the loop

## Commands
| Command | Description |
|---|---|
| `/start`, `/help` | usage |
| `/watch <mint>` | add token |
| `/unwatch <mint>` | remove token |
| `/list` | watchlist + wallets |
| `/price <mint>` | price / mcap / liquidity / volume / change |
| `/wallet <address>` | watch wallet transactions |
| `/unwallet <address>` | stop watching wallet |
| `/thresholds [price%] [vol x]` | view/set thresholds |

## Setup
1. Create a bot with [@BotFather](https://t.me/BotFather), copy the token.
2. `cp .env.example .env` and set `TELEGRAM_BOT_TOKEN`.
3. Run: `set -a; source .env; python3 bot/main.py`

## Deployment
- Docker: `docker build -t tg-alerts . && docker run --env-file .env -v $PWD/state.json:/app/state.json tg-alerts`
- Any VPS/systemd: run `python3 bot/main.py` with the env vars set.
- Config: `POLL_INTERVAL_SECONDS` (default 60), `SOLANA_RPC_URL`
  (default mainnet-beta public RPC; use a private RPC for heavy wallet use),
  `STATE_PATH` (default `state.json`).

## Tests
`python3 -m pytest tests/` (or run the test functions directly — no network).

## Architecture
`bot/main.py` long-polling + command routing + alert polling ·
`bot/alerts.py` pure alert logic · `bot/sources.py` DexScreener/RPC ·
`bot/store.py` JSON state.
