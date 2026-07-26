"""RSI mean-reversion strategy: compute RSI and turn it into a trade signal."""

from typing import Sequence

import pandas as pd

BUY = "BUY"
SELL = "SELL"
HOLD = "HOLD"


def compute_rsi(closes: Sequence[float], period: int = 14) -> float:
    """Return the latest RSI value (Wilder's smoothing) for a series of closes.

    Requires at least `period + 1` data points.
    """
    if len(closes) < period + 1:
        raise ValueError(f"need at least {period + 1} closes, got {len(closes)}")

    series = pd.Series(closes, dtype="float64")
    delta = series.diff().dropna()

    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)

    # Wilder's smoothing: seed with a simple average of the first `period`
    # deltas, then smooth each subsequent value into that average.
    avg_gain = gains.iloc[:period].mean()
    avg_loss = losses.iloc[:period].mean()

    for gain, loss in zip(gains.iloc[period:], losses.iloc[period:]):
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period

    if avg_loss == 0:
        return 100.0

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def generate_signal(rsi_value: float, oversold: float = 30, overbought: float = 70) -> str:
    """Turn an RSI reading into a BUY / SELL / HOLD signal."""
    if rsi_value <= oversold:
        return BUY
    if rsi_value >= overbought:
        return SELL
    return HOLD
