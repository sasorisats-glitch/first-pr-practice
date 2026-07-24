"""Risk guardrails: stop-loss, and a daily-loss kill switch."""

from dataclasses import dataclass, field


@dataclass
class RiskManager:
    stop_loss_pct: float
    max_daily_loss_pct: float
    starting_equity: float
    realized_pnl_today: float = 0.0
    halted: bool = field(default=False, init=False)

    def stop_loss_price(self, entry_price: float) -> float:
        return entry_price * (1 - self.stop_loss_pct)

    def should_stop_loss(self, entry_price: float, current_price: float) -> bool:
        return current_price <= self.stop_loss_price(entry_price)

    def record_trade_pnl(self, pnl: float) -> None:
        self.realized_pnl_today += pnl
        if self.starting_equity > 0:
            loss_pct = -self.realized_pnl_today / self.starting_equity
            if loss_pct >= self.max_daily_loss_pct:
                self.halted = True

    def reset_daily(self) -> None:
        self.realized_pnl_today = 0.0
        self.halted = False

    def can_open_position(self) -> bool:
        return not self.halted
