"""Strict parser for structured trade signals, e.g. from a signal channel.

Expected format (case-insensitive, SL/TP optional, symbol may use a slash):

    BUY BTCUSDT 45000 SL 44000 TP 46000
    SELL BTC/USDT 45000

Anything that doesn't cleanly match is rejected via SignalParseError rather
than guessed at -- a free-form message like "loading up on BTC here" should
never silently become a trade.
"""

import re
from dataclasses import dataclass
from typing import Optional


class SignalParseError(ValueError):
    pass


@dataclass(frozen=True)
class Signal:
    side: str  # "BUY" or "SELL"
    symbol: str
    price: float
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None


_NUMBER = r"[0-9]+(?:\.[0-9]+)?"
_SYMBOL = r"[A-Za-z0-9/]{5,20}"

_PATTERN = re.compile(
    rf"^\s*(?P<side>BUY|SELL)\s+(?P<symbol>{_SYMBOL})\s+(?P<price>{_NUMBER})"
    rf"(?:\s+SL\s+(?P<sl>{_NUMBER}))?"
    rf"(?:\s+TP\s+(?P<tp>{_NUMBER}))?"
    r"\s*$",
    re.IGNORECASE,
)


def parse_signal(text: str) -> Signal:
    match = _PATTERN.match(text.strip())
    if not match:
        raise SignalParseError(f"could not parse signal: {text!r}")

    side = match.group("side").upper()
    symbol = match.group("symbol").upper().replace("/", "")
    if not symbol.isalnum():
        raise SignalParseError(f"invalid symbol: {match.group('symbol')!r}")

    price = float(match.group("price"))
    if price <= 0:
        raise SignalParseError(f"price must be positive: {price}")

    sl = float(match.group("sl")) if match.group("sl") else None
    tp = float(match.group("tp")) if match.group("tp") else None

    if side == "BUY":
        if sl is not None and sl >= price:
            raise SignalParseError(
                f"stop-loss ({sl}) must be below entry price ({price}) for a BUY"
            )
        if tp is not None and tp <= price:
            raise SignalParseError(
                f"take-profit ({tp}) must be above entry price ({price}) for a BUY"
            )

    return Signal(side=side, symbol=symbol, price=price, stop_loss=sl, take_profit=tp)
