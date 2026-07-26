import pytest

from trading_bot.signal_parser import SignalParseError, parse_signal


def test_parses_full_buy_signal():
    signal = parse_signal("BUY BTCUSDT 45000 SL 44000 TP 46000")
    assert signal.side == "BUY"
    assert signal.symbol == "BTCUSDT"
    assert signal.price == 45000
    assert signal.stop_loss == 44000
    assert signal.take_profit == 46000


def test_parses_minimal_signal_without_sl_tp():
    signal = parse_signal("SELL ETHUSDT 3000")
    assert signal.side == "SELL"
    assert signal.symbol == "ETHUSDT"
    assert signal.price == 3000
    assert signal.stop_loss is None
    assert signal.take_profit is None


def test_is_case_insensitive():
    signal = parse_signal("buy btcusdt 45000 sl 44000 tp 46000")
    assert signal.side == "BUY"
    assert signal.symbol == "BTCUSDT"


def test_normalizes_slash_in_symbol():
    signal = parse_signal("BUY BTC/USDT 45000")
    assert signal.symbol == "BTCUSDT"


def test_handles_decimal_prices():
    signal = parse_signal("BUY BTCUSDT 45000.50 SL 44000.25 TP 46000.75")
    assert signal.price == 45000.50
    assert signal.stop_loss == 44000.25
    assert signal.take_profit == 46000.75


@pytest.mark.parametrize(
    "text",
    [
        "loading up on BTC here, looks good",  # free-form, not structured
        "BUY 45000",  # missing symbol
        "HOLD BTCUSDT 45000",  # invalid action
        "BUY BTCUSDT",  # missing price
        "BUY BTCUSDT -45000",  # negative price
        "",  # empty
        "BUY BTCUSDT abc",  # non-numeric price
    ],
)
def test_rejects_malformed_signals(text):
    with pytest.raises(SignalParseError):
        parse_signal(text)


def test_rejects_buy_with_stop_loss_above_entry():
    with pytest.raises(SignalParseError):
        parse_signal("BUY BTCUSDT 45000 SL 46000")


def test_rejects_buy_with_take_profit_below_entry():
    with pytest.raises(SignalParseError):
        parse_signal("BUY BTCUSDT 45000 TP 44000")
