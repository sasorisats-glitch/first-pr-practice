"""Executes parsed trade signals against Binance, reusing the same
BinanceClient (dry-run aware) and RiskManager (stop-loss / daily-loss halt)
as the RSI bot.

Semantics for spot trading:
  - BUY  opens a position, if one isn't already open for that symbol.
  - SELL closes the open position for that symbol, if one exists.
    (Binance Spot has no shorting, so a SELL signal never opens a new short.)

Per-signal stop-loss/take-profit (if the signal included them) take priority
over the RiskManager's default stop_loss_pct; otherwise the default applies.
"""

import logging
from dataclasses import dataclass
from typing import Dict, Optional

from trading_bot.client import BinanceClient
from trading_bot.risk import RiskManager
from trading_bot.signal_parser import Signal

logger = logging.getLogger(__name__)


@dataclass
class OpenPosition:
    entry_price: float
    quantity: float
    stop_loss: Optional[float]
    take_profit: Optional[float]


class SignalTrader:
    def __init__(self, client: BinanceClient, risk: RiskManager, quote_order_size: float):
        self.client = client
        self.risk = risk
        self.quote_order_size = quote_order_size
        self.positions: Dict[str, OpenPosition] = {}

    def handle_signal(self, signal: Signal) -> None:
        if signal.side == "BUY":
            self._handle_buy(signal)
        else:
            self._handle_sell(signal)

    def _handle_buy(self, signal: Signal) -> None:
        if signal.symbol in self.positions:
            logger.warning(
                "Ignoring BUY signal for %s: a position is already open", signal.symbol
            )
            return

        if not self.risk.can_open_position():
            logger.warning(
                "Risk manager halted trading (daily loss limit hit); ignoring BUY for %s",
                signal.symbol,
            )
            return

        current_price = self.client.get_current_price(signal.symbol)
        self.client.market_buy(signal.symbol, self.quote_order_size)

        stop_loss = signal.stop_loss
        if stop_loss is None:
            stop_loss = self.risk.stop_loss_price(current_price)

        self.positions[signal.symbol] = OpenPosition(
            entry_price=current_price,
            quantity=self.quote_order_size / current_price,
            stop_loss=stop_loss,
            take_profit=signal.take_profit,
        )
        logger.info(
            "Opened %s position: entry=%.8f stop_loss=%s take_profit=%s",
            signal.symbol,
            current_price,
            stop_loss,
            signal.take_profit,
        )

    def _handle_sell(self, signal: Signal) -> None:
        position = self.positions.get(signal.symbol)
        if position is None:
            logger.warning(
                "Ignoring SELL signal for %s: no open position to close", signal.symbol
            )
            return
        self._close_position(signal.symbol, position)

    def _close_position(self, symbol: str, position: OpenPosition) -> None:
        current_price = self.client.get_current_price(symbol)
        self.client.market_sell(symbol, position.quantity)
        pnl = (current_price - position.entry_price) * position.quantity
        self.risk.record_trade_pnl(pnl)
        logger.info("Closed %s position: exit=%.8f pnl=%.2f", symbol, current_price, pnl)
        del self.positions[symbol]

    def check_open_positions(self) -> None:
        """Poll current prices and close any position that hit its stop-loss
        or take-profit. Call this periodically (e.g. from a background loop)
        since signals only arrive on new messages, not continuously."""
        for symbol, position in list(self.positions.items()):
            current_price = self.client.get_current_price(symbol)
            if current_price <= position.stop_loss:
                logger.warning(
                    "Stop-loss hit for %s at %.8f (stop_loss=%.8f)",
                    symbol,
                    current_price,
                    position.stop_loss,
                )
                self._close_position(symbol, position)
            elif position.take_profit is not None and current_price >= position.take_profit:
                logger.info(
                    "Take-profit hit for %s at %.8f (take_profit=%.8f)",
                    symbol,
                    current_price,
                    position.take_profit,
                )
                self._close_position(symbol, position)
