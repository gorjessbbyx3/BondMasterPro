"""Trade model for recording bond transactions."""

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Optional


class TradeType(Enum):
    BUY = "buy"
    SELL = "sell"


class TradeStatus(Enum):
    PENDING = "pending"
    EXECUTED = "executed"
    SETTLED = "settled"
    CANCELLED = "cancelled"
    FAILED = "failed"


@dataclass
class Trade:
    """Represents a bond trade transaction."""

    trade_id: str
    bond_isin: str
    trade_type: TradeType
    quantity: int
    price: float
    trade_date: date
    settlement_date: Optional[date] = None
    status: TradeStatus = TradeStatus.PENDING
    commission: float = 0.0
    notes: str = ""
    created_at: Optional[datetime] = None

    def __post_init__(self):
        if self.quantity <= 0:
            raise ValueError("Trade quantity must be positive")
        if self.price <= 0:
            raise ValueError("Trade price must be positive")
        if self.commission < 0:
            raise ValueError("Commission cannot be negative")
        if self.settlement_date and self.settlement_date < self.trade_date:
            raise ValueError("Settlement date cannot be before trade date")
        if self.created_at is None:
            self.created_at = datetime.now()

    @property
    def total_cost(self) -> float:
        """Calculate total cost of the trade including commission."""
        base = self.quantity * self.price
        if self.trade_type == TradeType.BUY:
            return base + self.commission
        return base - self.commission

    @property
    def net_amount(self) -> float:
        """Net cash flow from the trade (positive = cash outflow)."""
        if self.trade_type == TradeType.BUY:
            return -self.total_cost
        return self.total_cost

    def execute(self) -> None:
        """Mark the trade as executed."""
        if self.status != TradeStatus.PENDING:
            raise ValueError(
                f"Cannot execute trade in {self.status.value} status"
            )
        self.status = TradeStatus.EXECUTED

    def settle(self) -> None:
        """Mark the trade as settled."""
        if self.status != TradeStatus.EXECUTED:
            raise ValueError(
                f"Cannot settle trade in {self.status.value} status"
            )
        self.status = TradeStatus.SETTLED

    def cancel(self) -> None:
        """Cancel the trade."""
        if self.status in (TradeStatus.SETTLED, TradeStatus.FAILED):
            raise ValueError(
                f"Cannot cancel trade in {self.status.value} status"
            )
        self.status = TradeStatus.CANCELLED
