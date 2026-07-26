"""Receives trade signals (e.g. forwarded from a WhatsApp channel by
whatsapp_listener/) over HTTP and executes them against Binance.

This endpoint places real orders once DRY_RUN=false, so it requires a
shared secret on every request -- set WEBHOOK_SECRET in .env and configure
the same value in whatsapp_listener/config.js. Do not expose this port to
the public internet; run it locally or behind a private tunnel only.

Usage:
    python webhook_server.py

POST /signal
    Headers: X-Webhook-Secret: <your secret>
    Body (JSON): {"text": "BUY BTCUSDT 45000 SL 44000 TP 46000"}
"""

import logging
import threading
import time

from flask import Flask, jsonify, request

from trading_bot.client import BinanceClient
from trading_bot.config import Config
from trading_bot.risk import RiskManager
from trading_bot.signal_parser import SignalParseError, parse_signal
from trading_bot.signal_trader import SignalTrader

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)


def _poll_positions_forever(trader: SignalTrader, interval_seconds: int) -> None:
    while True:
        try:
            trader.check_open_positions()
        except Exception:
            logger.exception("Error while polling open positions")
        time.sleep(interval_seconds)


def create_app() -> Flask:
    config = Config.from_env()

    if not config.webhook_secret:
        raise SystemExit(
            "WEBHOOK_SECRET must be set in .env before running webhook_server.py "
            "-- this endpoint can place real trades, so it must not accept "
            "unauthenticated requests."
        )
    if not config.api_key or not config.api_secret:
        raise SystemExit(
            "BINANCE_API_KEY and BINANCE_API_SECRET must be set (see .env.example)."
        )

    if not config.dry_run:
        logger.warning(
            "*** LIVE TRADING MODE ENABLED *** Signals received on this webhook "
            "will place real orders with real funds. Press Ctrl+C now to abort "
            "if this is unintended."
        )

    client = BinanceClient(config.api_key, config.api_secret, dry_run=config.dry_run)
    starting_balance = client.get_asset_balance("USDT")
    risk = RiskManager(
        stop_loss_pct=config.stop_loss_pct,
        max_daily_loss_pct=config.max_daily_loss_pct,
        starting_equity=starting_balance,
    )
    trader = SignalTrader(client, risk, config.quote_order_size)

    app.config["TRADER"] = trader
    app.config["WEBHOOK_SECRET"] = config.webhook_secret

    poll_thread = threading.Thread(
        target=_poll_positions_forever,
        args=(trader, config.poll_interval_seconds),
        daemon=True,
    )
    poll_thread.start()

    return app


@app.route("/signal", methods=["POST"])
def receive_signal():
    if request.headers.get("X-Webhook-Secret") != app.config.get("WEBHOOK_SECRET"):
        return jsonify({"error": "unauthorized"}), 401

    payload = request.get_json(silent=True) or {}
    text = payload.get("text", "")
    if not text:
        return jsonify({"error": "missing 'text' field"}), 400

    try:
        signal = parse_signal(text)
    except SignalParseError as exc:
        logger.warning("Rejected unparseable signal: %s", text)
        return jsonify({"error": str(exc)}), 400

    trader: SignalTrader = app.config["TRADER"]
    trader.handle_signal(signal)
    return jsonify(
        {
            "side": signal.side,
            "symbol": signal.symbol,
            "price": signal.price,
            "stop_loss": signal.stop_loss,
            "take_profit": signal.take_profit,
        }
    )


if __name__ == "__main__":
    config = Config.from_env()
    flask_app = create_app()
    flask_app.run(host="127.0.0.1", port=config.webhook_port)
