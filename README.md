# first-pr-practice

A tiny calculator module, used to practice the GitHub pull request workflow.

## Usage

```python
from calculator import add, subtract, multiply, divide

add(2, 3)       # 5
subtract(5, 3)  # 2
multiply(4, 3)  # 12
divide(6, 3)    # 2.0
```

## Tests

```bash
pytest
```

## Binance trading bot

This repo also contains a small RSI mean-reversion trading bot for Binance
Spot (`trading_bot/`, entry point `main.py`).

**⚠️ Real money warning:** this bot can place live orders on your Binance
account. Read this whole section before setting `DRY_RUN=false`.

### How it works

- Every `POLL_INTERVAL_SECONDS`, it fetches recent candles for `SYMBOL` and
  computes a 14-period RSI (Wilder's smoothing).
- RSI at or below `RSI_OVERSOLD` → buy `QUOTE_ORDER_SIZE` worth of the asset.
- While in a position, it sells if RSI rises to `RSI_OVERBOUGHT` **or** if
  price falls to the stop-loss level (`STOP_LOSS_PCT` below entry).
- If realized losses for the day exceed `MAX_DAILY_LOSS_PCT` of your starting
  balance, the risk manager halts new buys until you restart the bot.

### Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # then edit .env with your API key/secret and settings
python main.py
```

Get API keys at https://www.binance.com/en/my/settings/api-management.
Restrict the key to spot trading, disable withdrawals, and set an IP
allowlist. Never commit your `.env` file.

### Safety notes

- `DRY_RUN=true` (the default in `.env.example`) logs every decision and
  simulated order without touching your real balance or placing any order.
  Run it this way first and confirm the signals and logs look sane.
- The stop-loss and daily-loss-halt guardrails reduce risk but do not
  eliminate it — exchange outages, slippage, and API errors can still cause
  losses beyond the configured limits.
- Only switch `DRY_RUN=false` once you've reviewed the strategy in
  `trading_bot/strategy.py` and the risk limits in `trading_bot/risk.py` and
  are comfortable with them, and start with a small `QUOTE_ORDER_SIZE`.
- This is a simple educational strategy, not financial advice — RSI mean
  reversion can and will lose money in trending markets.

### Tests

```bash
pytest tests/test_strategy.py tests/test_risk.py
```

There's also a manual, offline end-to-end simulation that drives the real
`TradingBot`/`BinanceClient`/`RiskManager` through a scripted price series
(buy on oversold, stop-loss, RSI-based sell) without any network access or
API keys, and asserts no real order-placing call is ever made in dry-run
mode:

```bash
python tests/manual/dry_run_sim.py
```

## WhatsApp signal trading

In addition to the RSI bot, this repo can execute structured trade signals
forwarded from a WhatsApp chat: `whatsapp_listener/` (Node.js) reads messages
from a chat you configure and forwards them to `webhook_server.py` (Python),
which parses each message and, if it's a clean signal, executes it on
Binance using the same `BinanceClient`/`RiskManager` as the RSI bot.

**⚠️ Read this before using it:**

- **WhatsApp ToS / ban risk.** `whatsapp_listener/` uses `whatsapp-web.js`,
  an unofficial library that automates WhatsApp Web. This is not sanctioned
  by WhatsApp's Terms of Service and the linked WhatsApp account can be
  banned. Use an account you're comfortable losing access to, not your only
  phone number.
- **Third-party signal risk.** Trades execute automatically based on
  messages from a channel you don't control. There's no way for this code to
  verify a signal is sound, timely, or not part of a pump-and-dump — you are
  fully trusting whoever posts to that channel. A bad or malicious signal
  becomes a real trade with no human check in between.
- Only clean, structured signals are ever acted on; anything ambiguous is
  rejected rather than guessed at (see the signal format below).

### Signal format

`webhook_server.py` only accepts messages matching (case-insensitive):

```
BUY BTCUSDT 45000 SL 44000 TP 46000
SELL BTCUSDT 45000
```

`SL`/`TP` are optional. `BUY` opens a position if none is already open for
that symbol; `SELL` closes the open position for that symbol (Binance Spot
has no shorting, so `SELL` never opens a new position). Anything that
doesn't match this shape — free-form commentary, missing fields, an invalid
symbol — is rejected and logged, not traded.

### Setup

1. **Python webhook server** — handles parsing and order execution:

   ```bash
   pip install -r requirements.txt
   cp .env.example .env   # fill in Binance keys, and set WEBHOOK_SECRET to a long random value
   python webhook_server.py
   ```

   Keep `DRY_RUN=true` until you've watched it handle real signals correctly.

2. **WhatsApp listener** — forwards messages from a chat to the webhook:

   ```bash
   cd whatsapp_listener
   npm install
   cp .env.example .env
   npm run list-chats   # scan the printed QR code with WhatsApp (Linked Devices),
                         # then copy the target chat's ID into .env as TARGET_CHAT_ID
   npm start
   ```

   Set `WEBHOOK_SECRET` in `whatsapp_listener/.env` to the exact same value
   as in the Python bot's `.env`.

Both `.env` files are gitignored. Neither component can run in this
project's CI or in a sandboxed session without real network access to
WhatsApp/Binance — run them on your own machine.

### Tests

```bash
pytest tests/test_signal_parser.py tests/test_signal_trader.py tests/test_webhook_server.py
```

These cover signal parsing (valid and malformed input), buy/sell/close
logic, and the webhook's auth check — all without any network calls. There's
no automated test for `whatsapp_listener/` itself since it requires a live,
linked WhatsApp session.
