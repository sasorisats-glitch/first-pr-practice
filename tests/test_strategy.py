import pytest

from trading_bot.strategy import BUY, HOLD, SELL, compute_rsi, generate_signal


def test_compute_rsi_all_gains_is_100():
    closes = [float(i) for i in range(1, 20)]  # strictly increasing
    assert compute_rsi(closes, period=14) == 100.0


def test_compute_rsi_all_losses_is_0():
    closes = [float(i) for i in range(20, 1, -1)]  # strictly decreasing
    assert compute_rsi(closes, period=14) == 0.0


def test_compute_rsi_known_value():
    # Classic textbook example series for a 14-period RSI.
    closes = [
        44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42,
        45.84, 46.08, 45.89, 46.03, 45.61, 46.28, 46.28,
    ]
    rsi_value = compute_rsi(closes, period=14)
    assert 65 < rsi_value < 75


def test_compute_rsi_raises_when_not_enough_data():
    with pytest.raises(ValueError):
        compute_rsi([1.0, 2.0, 3.0], period=14)


def test_generate_signal_buy_on_oversold():
    assert generate_signal(25, oversold=30, overbought=70) == BUY


def test_generate_signal_sell_on_overbought():
    assert generate_signal(75, oversold=30, overbought=70) == SELL


def test_generate_signal_hold_in_between():
    assert generate_signal(50, oversold=30, overbought=70) == HOLD


def test_generate_signal_boundaries_are_inclusive():
    assert generate_signal(30, oversold=30, overbought=70) == BUY
    assert generate_signal(70, oversold=30, overbought=70) == SELL
