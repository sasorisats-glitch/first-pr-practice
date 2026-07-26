"""Configuration loaded from environment variables (see .env.example)."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _float(name: str, default: float) -> float:
    value = os.getenv(name)
    return default if value is None else float(value)


def _int(name: str, default: int) -> int:
    value = os.getenv(name)
    return default if value is None else int(value)


@dataclass(frozen=True)
class Config:
    api_key: str
    api_secret: str
    symbol: str
    interval: str
    rsi_period: int
    rsi_oversold: float
    rsi_overbought: float
    quote_order_size: float
    stop_loss_pct: float
    max_daily_loss_pct: float
    poll_interval_seconds: int
    dry_run: bool
    webhook_secret: str
    webhook_port: int

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            api_key=os.getenv("BINANCE_API_KEY", ""),
            api_secret=os.getenv("BINANCE_API_SECRET", ""),
            symbol=os.getenv("SYMBOL", "BTCUSDT"),
            interval=os.getenv("INTERVAL", "1h"),
            rsi_period=_int("RSI_PERIOD", 14),
            rsi_oversold=_float("RSI_OVERSOLD", 30),
            rsi_overbought=_float("RSI_OVERBOUGHT", 70),
            quote_order_size=_float("QUOTE_ORDER_SIZE", 25),
            stop_loss_pct=_float("STOP_LOSS_PCT", 0.03),
            max_daily_loss_pct=_float("MAX_DAILY_LOSS_PCT", 0.05),
            poll_interval_seconds=_int("POLL_INTERVAL_SECONDS", 60),
            dry_run=_bool("DRY_RUN", True),
            webhook_secret=os.getenv("WEBHOOK_SECRET", ""),
            webhook_port=_int("WEBHOOK_PORT", 8000),
        )
