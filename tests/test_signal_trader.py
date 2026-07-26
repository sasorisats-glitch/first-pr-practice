from trading_bot.risk import RiskManager
from trading_bot.signal_parser import parse_signal
from trading_bot.signal_trader import SignalTrader


class FakeClient:
    """Stand-in for BinanceClient: no network, just tracks calls and returns
    a scriptable current price."""

    def __init__(self, price: float):
        self.price = price
        self.buys = []
        self.sells = []

    def get_current_price(self, symbol):
        return self.price

    def market_buy(self, symbol, quote_order_qty):
        self.buys.append((symbol, quote_order_qty))
        return {"status": "DRY_RUN"}

    def market_sell(self, symbol, quantity):
        self.sells.append((symbol, quantity))
        return {"status": "DRY_RUN"}


def make_trader(price=45000.0, quote_order_size=25.0, stop_loss_pct=0.03):
    client = FakeClient(price)
    risk = RiskManager(stop_loss_pct=stop_loss_pct, max_daily_loss_pct=0.05, starting_equity=1000.0)
    trader = SignalTrader(client, risk, quote_order_size)
    return trader, client, risk


def test_buy_signal_opens_position():
    trader, client, _ = make_trader(price=45000.0)
    signal = parse_signal("BUY BTCUSDT 45000 SL 44000 TP 46000")

    trader.handle_signal(signal)

    assert client.buys == [("BTCUSDT", 25.0)]
    position = trader.positions["BTCUSDT"]
    assert position.entry_price == 45000.0
    assert position.stop_loss == 44000
    assert position.take_profit == 46000


def test_buy_signal_without_sl_uses_risk_manager_default():
    trader, client, risk = make_trader(price=100.0, stop_loss_pct=0.10)
    signal = parse_signal("BUY XYZUSDT 100")

    trader.handle_signal(signal)

    assert trader.positions["XYZUSDT"].stop_loss == risk.stop_loss_price(100.0)


def test_duplicate_buy_signal_is_ignored_while_position_open():
    trader, client, _ = make_trader(price=45000.0)
    trader.handle_signal(parse_signal("BUY BTCUSDT 45000"))
    trader.handle_signal(parse_signal("BUY BTCUSDT 45500"))

    assert len(client.buys) == 1


def test_sell_signal_closes_open_position():
    trader, client, risk = make_trader(price=45000.0)
    trader.handle_signal(parse_signal("BUY BTCUSDT 45000"))

    client.price = 46000.0
    trader.handle_signal(parse_signal("SELL BTCUSDT 46000"))

    assert client.sells and client.sells[0][0] == "BTCUSDT"
    assert "BTCUSDT" not in trader.positions
    assert risk.realized_pnl_today > 0


def test_sell_signal_ignored_when_no_open_position():
    trader, client, _ = make_trader()
    trader.handle_signal(parse_signal("SELL BTCUSDT 45000"))
    assert client.sells == []


def test_buy_signal_ignored_when_risk_manager_halted():
    trader, client, risk = make_trader()
    risk.halted = True
    trader.handle_signal(parse_signal("BUY BTCUSDT 45000"))
    assert client.buys == []


def test_check_open_positions_closes_on_stop_loss():
    trader, client, risk = make_trader(price=45000.0, stop_loss_pct=0.02)
    trader.handle_signal(parse_signal("BUY BTCUSDT 45000"))

    client.price = 44000.0  # below the 2% stop-loss (44100)
    trader.check_open_positions()

    assert client.sells
    assert "BTCUSDT" not in trader.positions


def test_check_open_positions_closes_on_take_profit():
    trader, client, _ = make_trader(price=45000.0)
    trader.handle_signal(parse_signal("BUY BTCUSDT 45000 TP 46000"))

    client.price = 46500.0
    trader.check_open_positions()

    assert client.sells
    assert "BTCUSDT" not in trader.positions


def test_check_open_positions_leaves_position_open_when_neither_hit():
    trader, client, _ = make_trader(price=45000.0)
    trader.handle_signal(parse_signal("BUY BTCUSDT 45000 SL 44000 TP 46000"))

    client.price = 45200.0
    trader.check_open_positions()

    assert client.sells == []
    assert "BTCUSDT" in trader.positions
