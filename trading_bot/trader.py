"""Main trading loop tying together the client, strategy, and risk manager."""

import logging
import time
from typing import Optional

from trading_bot.client import BinanceClient
from trading_bot.config import Config
from trading_bot.risk import RiskManager
from trading_bot.strategy import BUY, SELL, compute_rsi, generate_signal

logger = logging.getLogger(__name__)


class TradingBot:
    def __init__(self, config: Config, client: BinanceClient, risk: RiskManager):
        self.config = config
        self.client = client
        self.risk = risk
        self.entry_price: Optional[float] = None
        self.position_quantity: float = 0.0

    @property
    def in_position(self) -> bool:
        return self.entry_price is not None

    def run_once(self) -> None:
        cfg = self.config
        closes = self.client.get_closes(cfg.symbol, cfg.interval, limit=cfg.rsi_period + 50)
        rsi_value = compute_rsi(closes, cfg.rsi_period)
        signal = generate_signal(rsi_value, cfg.rsi_oversold, cfg.rsi_overbought)
        current_price = closes[-1]

        logger.info("symbol=%s rsi=%.2f signal=%s price=%.2f", cfg.symbol, rsi_value, signal, current_price)

        if self.in_position:
            if self.risk.should_stop_loss(self.entry_price, current_price):
                logger.warning("Stop-loss triggered at price=%.2f entry=%.2f", current_price, self.entry_price)
                self._sell(current_price)
            elif signal == SELL:
                self._sell(current_price)
            return

        if signal == BUY:
            if not self.risk.can_open_position():
                logger.warning("Risk manager halted trading (daily loss limit hit); skipping BUY")
                return
            self._buy(current_price)

    def _buy(self, price: float) -> None:
        cfg = self.config
        self.client.market_buy(cfg.symbol, cfg.quote_order_size)
        self.entry_price = price
        self.position_quantity = cfg.quote_order_size / price
        logger.info("Opened position: entry_price=%.2f quantity=%.8f", price, self.position_quantity)

    def _sell(self, price: float) -> None:
        self.client.market_sell(self.config.symbol, self.position_quantity)
        pnl = (price - self.entry_price) * self.position_quantity
        self.risk.record_trade_pnl(pnl)
        logger.info("Closed position: exit_price=%.2f pnl=%.2f", price, pnl)
        self.entry_price = None
        self.position_quantity = 0.0

    def run_forever(self) -> None:
        logger.info(
            "Starting trading bot: symbol=%s dry_run=%s poll_interval=%ss",
            self.config.symbol,
            self.config.dry_run,
            self.config.poll_interval_seconds,
        )
        while True:
            try:
                self.run_once()
            except Exception:
                logger.exception("Error during trading loop iteration; will retry next cycle")
            time.sleep(self.config.poll_interval_seconds)
