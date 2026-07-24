"""Offline dry-run simulation of the trading bot's full pipeline.

This does NOT hit the real Binance API — it feeds a scripted, synthetic
price series into the real TradingBot/BinanceClient/RiskManager code so you
can sanity-check the bot end to end without network access or API keys:
  - RSI + signal generation behaves as expected
  - the bot buys on oversold, then sells on stop-loss OR overbought
  - dry_run=True means the real order-placing binance.Client methods are
    NEVER invoked

Run from the repo root:

    python tests/manual/dry_run_sim.py

This is a manual/illustrative script, not a pytest test — it prints a
running log and a summary rather than asserting individual behaviors (that's
what tests/test_strategy.py and tests/test_risk.py are for).
"""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from trading_bot.client import BinanceClient
from trading_bot.config import Config
from trading_bot.risk import RiskManager
from trading_bot.trader import TradingBot

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

# --- Build a synthetic price series ---------------------------------------
# Phase 1: drift down into oversold territory (RSI period=14 needs 15+ points)
down = [100 - i * 0.8 for i in range(20)]          # 100 -> 84.8, steadily falling => low RSI
# Phase 2: sharp further drop to trigger stop-loss after entry
crash = [down[-1] - i * 3 for i in range(1, 4)]     # sudden drop
# Phase 3: recovery and rally into overbought territory
rally = [crash[-1] + i * 2 for i in range(1, 20)]

FULL_SERIES = down + crash + rally

real_order_calls = []


class FakeRealBinanceOrderMethods:
    """Stand-ins for the *real* python-binance order methods.

    If dry_run logic is broken and these ever get called, we want a loud
    failure, not a silent real trade.
    """

    def order_market_buy(self, **kwargs):
        real_order_calls.append(("order_market_buy", kwargs))
        raise AssertionError("REAL order_market_buy was called in dry-run mode!")

    def order_market_sell(self, **kwargs):
        real_order_calls.append(("order_market_sell", kwargs))
        raise AssertionError("REAL order_market_sell was called in dry-run mode!")


class SimBinanceClient(BinanceClient):
    """Same class under test, but get_closes/get_current_price/get_asset_balance
    are fed from our synthetic series instead of a real network call, and the
    underlying python-binance Client is swapped for one whose real order
    methods raise if ever touched."""

    def __init__(self, dry_run: bool):
        self.dry_run = dry_run
        self._client = FakeRealBinanceOrderMethods()
        self._i = 0

    def get_closes(self, symbol, interval, limit):
        # advance one step per polling cycle, always returning the last `limit` closes
        self._i += 1
        end = min(20 + self._i, len(FULL_SERIES))
        window = FULL_SERIES[max(0, end - limit):end]
        return window

    def get_current_price(self, symbol):
        return FULL_SERIES[min(19 + self._i, len(FULL_SERIES) - 1)]

    def get_asset_balance(self, asset):
        return 1000.0  # pretend starting USDT balance


def main():
    config = Config(
        api_key="unused-in-sim",
        api_secret="unused-in-sim",
        symbol="BTCUSDT",
        interval="1h",
        rsi_period=14,
        rsi_oversold=30,
        rsi_overbought=70,
        quote_order_size=25,
        stop_loss_pct=0.05,
        max_daily_loss_pct=0.05,
        poll_interval_seconds=0,
        dry_run=True,
    )

    client = SimBinanceClient(dry_run=True)
    risk = RiskManager(
        stop_loss_pct=config.stop_loss_pct,
        max_daily_loss_pct=config.max_daily_loss_pct,
        starting_equity=client.get_asset_balance("USDT"),
    )
    bot = TradingBot(config, client, risk)

    steps = len(FULL_SERIES) - 20
    for step in range(steps):
        print(f"\n--- cycle {step + 1} (in_position={bot.in_position}) ---")
        bot.run_once()

    print("\n=== SUMMARY ===")
    print(f"Real (live) order calls made: {len(real_order_calls)} (must be 0)")
    print(f"Final realized PnL today: {risk.realized_pnl_today:.2f}")
    print(f"Risk manager halted: {risk.halted}")
    assert len(real_order_calls) == 0, "dry-run leaked into a real order call!"
    print("PASS: no real orders were placed during dry-run simulation.")


if __name__ == "__main__":
    main()
