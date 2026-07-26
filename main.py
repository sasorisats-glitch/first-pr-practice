"""Entry point for the Binance RSI mean-reversion trading bot.

Usage:
    cp .env.example .env   # then fill in your API key/secret and settings
    python main.py
"""

import logging

from trading_bot.client import BinanceClient
from trading_bot.config import Config
from trading_bot.risk import RiskManager
from trading_bot.trader import TradingBot

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


def main() -> None:
    config = Config.from_env()

    if not config.dry_run:
        logger.warning(
            "*** LIVE TRADING MODE ENABLED *** This bot will place real orders "
            "with real funds on symbol=%s. Press Ctrl+C now to abort if this is "
            "unintended.",
            config.symbol,
        )

    if not config.api_key or not config.api_secret:
        raise SystemExit(
            "BINANCE_API_KEY and BINANCE_API_SECRET must be set (see .env.example)."
        )

    client = BinanceClient(config.api_key, config.api_secret, dry_run=config.dry_run)
    starting_balance = client.get_asset_balance("USDT")
    risk = RiskManager(
        stop_loss_pct=config.stop_loss_pct,
        max_daily_loss_pct=config.max_daily_loss_pct,
        starting_equity=starting_balance,
    )
    bot = TradingBot(config, client, risk)
    bot.run_forever()


if __name__ == "__main__":
    main()
