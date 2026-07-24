"""Thin wrapper around python-binance so the bot can run in dry-run or live mode."""

import logging
from typing import List

from binance.client import Client

logger = logging.getLogger(__name__)


class BinanceClient:
    def __init__(self, api_key: str, api_secret: str, dry_run: bool = True):
        self.dry_run = dry_run
        self._client = Client(api_key, api_secret)

    def get_closes(self, symbol: str, interval: str, limit: int) -> List[float]:
        klines = self._client.get_klines(symbol=symbol, interval=interval, limit=limit)
        return [float(k[4]) for k in klines]  # index 4 = close price

    def get_current_price(self, symbol: str) -> float:
        ticker = self._client.get_symbol_ticker(symbol=symbol)
        return float(ticker["price"])

    def get_asset_balance(self, asset: str) -> float:
        balance = self._client.get_asset_balance(asset=asset)
        return float(balance["free"]) if balance else 0.0

    def market_buy(self, symbol: str, quote_order_qty: float) -> dict:
        if self.dry_run:
            logger.info(
                "[DRY RUN] Would BUY %s worth %.2f of quote currency", symbol, quote_order_qty
            )
            return {"status": "DRY_RUN", "side": "BUY", "symbol": symbol, "quoteOrderQty": quote_order_qty}
        logger.warning("Placing LIVE market buy order: %s quoteOrderQty=%.2f", symbol, quote_order_qty)
        return self._client.order_market_buy(symbol=symbol, quoteOrderQty=quote_order_qty)

    def market_sell(self, symbol: str, quantity: float) -> dict:
        if self.dry_run:
            logger.info("[DRY RUN] Would SELL %s quantity=%.8f", symbol, quantity)
            return {"status": "DRY_RUN", "side": "SELL", "symbol": symbol, "quantity": quantity}
        logger.warning("Placing LIVE market sell order: %s quantity=%.8f", symbol, quantity)
        return self._client.order_market_sell(symbol=symbol, quantity=quantity)
