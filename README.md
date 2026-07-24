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
