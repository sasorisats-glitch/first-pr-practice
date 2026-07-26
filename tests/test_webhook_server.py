import os

os.environ.setdefault("BINANCE_API_KEY", "test-key")
os.environ.setdefault("BINANCE_API_SECRET", "test-secret")
os.environ.setdefault("WEBHOOK_SECRET", "test-webhook-secret")
os.environ["DRY_RUN"] = "true"

import pytest

import webhook_server
from trading_bot.client import BinanceClient


class FakeBinanceClient(BinanceClient):
    def __init__(self, *_args, **_kwargs):
        self.dry_run = True

    def get_current_price(self, symbol):
        return 45000.0

    def get_asset_balance(self, asset):
        return 1000.0

    def market_buy(self, symbol, quote_order_qty):
        return {"status": "DRY_RUN"}

    def market_sell(self, symbol, quantity):
        return {"status": "DRY_RUN"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(webhook_server, "BinanceClient", FakeBinanceClient)
    app = webhook_server.create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_rejects_request_without_secret(client):
    resp = client.post("/signal", json={"text": "BUY BTCUSDT 45000"})
    assert resp.status_code == 401


def test_rejects_request_with_wrong_secret(client):
    resp = client.post(
        "/signal",
        json={"text": "BUY BTCUSDT 45000"},
        headers={"X-Webhook-Secret": "wrong"},
    )
    assert resp.status_code == 401


def test_accepts_valid_signal_with_correct_secret(client):
    resp = client.post(
        "/signal",
        json={"text": "BUY BTCUSDT 45000 SL 44000 TP 46000"},
        headers={"X-Webhook-Secret": "test-webhook-secret"},
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["side"] == "BUY"
    assert body["symbol"] == "BTCUSDT"


def test_rejects_malformed_signal_text(client):
    resp = client.post(
        "/signal",
        json={"text": "loading up on BTC here"},
        headers={"X-Webhook-Secret": "test-webhook-secret"},
    )
    assert resp.status_code == 400
