from trading_bot.risk import RiskManager


def make_risk(**overrides):
    defaults = dict(stop_loss_pct=0.03, max_daily_loss_pct=0.05, starting_equity=1000.0)
    defaults.update(overrides)
    return RiskManager(**defaults)


def test_stop_loss_price():
    risk = make_risk(stop_loss_pct=0.10)
    assert risk.stop_loss_price(100) == 90


def test_should_stop_loss_triggers_below_threshold():
    risk = make_risk(stop_loss_pct=0.10)
    assert risk.should_stop_loss(entry_price=100, current_price=89) is True


def test_should_stop_loss_does_not_trigger_above_threshold():
    risk = make_risk(stop_loss_pct=0.10)
    assert risk.should_stop_loss(entry_price=100, current_price=95) is False


def test_can_open_position_initially_true():
    risk = make_risk()
    assert risk.can_open_position() is True


def test_halts_after_max_daily_loss_exceeded():
    risk = make_risk(starting_equity=1000.0, max_daily_loss_pct=0.05)
    risk.record_trade_pnl(-60.0)  # 6% loss > 5% limit
    assert risk.can_open_position() is False


def test_does_not_halt_below_max_daily_loss():
    risk = make_risk(starting_equity=1000.0, max_daily_loss_pct=0.05)
    risk.record_trade_pnl(-30.0)  # 3% loss < 5% limit
    assert risk.can_open_position() is True


def test_reset_daily_clears_halt():
    risk = make_risk(starting_equity=1000.0, max_daily_loss_pct=0.05)
    risk.record_trade_pnl(-60.0)
    assert risk.halted is True
    risk.reset_daily()
    assert risk.can_open_position() is True
    assert risk.realized_pnl_today == 0.0
