"""Trading service for executing and managing bond trades."""

from datetime import date, timedelta
from typing import Dict, List, Optional

from bondmasterpro.models.bond import Bond
from bondmasterpro.models.portfolio import Portfolio
from bondmasterpro.models.trade import Trade, TradeStatus, TradeType


class InsufficientFundsError(Exception):
    """Raised when a portfolio has insufficient funds for a trade."""
    pass


class InsufficientPositionError(Exception):
    """Raised when a portfolio has insufficient bonds for a sell trade."""
    pass


class TradingService:
    """Service for executing bond trades against portfolios."""

    def __init__(self, default_settlement_days: int = 2):
        self.default_settlement_days = default_settlement_days
        self._trade_history: List[Trade] = []

    def create_trade(
        self,
        bond_isin: str,
        trade_type: TradeType,
        quantity: int,
        price: float,
        trade_date: Optional[date] = None,
        commission: float = 0.0,
        notes: str = "",
    ) -> Trade:
        """Create a new trade order."""
        if trade_date is None:
            trade_date = date.today()

        settlement_date = self._calculate_settlement_date(trade_date)
        trade_id = self._generate_trade_id()

        trade = Trade(
            trade_id=trade_id,
            bond_isin=bond_isin,
            trade_type=trade_type,
            quantity=quantity,
            price=price,
            trade_date=trade_date,
            settlement_date=settlement_date,
            commission=commission,
            notes=notes,
        )

        self._trade_history.append(trade)
        return trade

    def execute_trade(
        self,
        trade: Trade,
        portfolio: Portfolio,
        bond: Bond,
    ) -> None:
        """Execute a trade against a portfolio.

        Validates the trade, updates portfolio positions and cash balance.
        """
        self._validate_trade(trade, portfolio, bond)

        if trade.trade_type == TradeType.BUY:
            cost = trade.total_cost
            if portfolio.cash_balance < cost:
                raise InsufficientFundsError(
                    f"Insufficient funds: need {cost:.2f}, "
                    f"have {portfolio.cash_balance:.2f}"
                )
            portfolio.cash_balance -= cost
            portfolio.add_position(bond, trade.quantity, trade.price)
        else:
            # Sell
            if bond.isin not in portfolio.positions:
                raise InsufficientPositionError(
                    f"No position in {bond.isin} to sell"
                )
            pos = portfolio.positions[bond.isin]
            if pos.quantity < trade.quantity:
                raise InsufficientPositionError(
                    f"Insufficient position: need {trade.quantity}, "
                    f"have {pos.quantity}"
                )
            proceeds = trade.total_cost
            portfolio.cash_balance += proceeds
            portfolio.remove_position(bond.isin, trade.quantity)

        trade.execute()

    def settle_trade(self, trade: Trade) -> None:
        """Settle an executed trade."""
        trade.settle()

    def cancel_trade(self, trade: Trade, portfolio: Portfolio, bond: Bond) -> None:
        """Cancel a trade and reverse its effects if it was executed."""
        if trade.status == TradeStatus.EXECUTED:
            # Reverse the trade effects
            if trade.trade_type == TradeType.BUY:
                portfolio.cash_balance += trade.total_cost
                portfolio.remove_position(bond.isin, trade.quantity)
            else:
                portfolio.cash_balance -= trade.total_cost
                portfolio.add_position(bond, trade.quantity, trade.price)

        trade.cancel()

    def get_trade_history(
        self,
        bond_isin: Optional[str] = None,
        trade_type: Optional[TradeType] = None,
        status: Optional[TradeStatus] = None,
    ) -> List[Trade]:
        """Retrieve trade history with optional filters."""
        trades = self._trade_history

        if bond_isin:
            trades = [t for t in trades if t.bond_isin == bond_isin]
        if trade_type:
            trades = [t for t in trades if t.trade_type == trade_type]
        if status:
            trades = [t for t in trades if t.status == status]

        return sorted(trades, key=lambda t: t.trade_date, reverse=True)

    def calculate_pnl(
        self,
        bond_isin: str,
        current_price: float,
    ) -> Dict[str, float]:
        """Calculate realized and unrealized P&L for a bond."""
        trades = self.get_trade_history(bond_isin=bond_isin)

        total_bought = 0
        total_sold = 0
        total_buy_cost = 0.0
        total_sell_proceeds = 0.0
        current_quantity = 0

        for trade in trades:
            if trade.status in (TradeStatus.CANCELLED, TradeStatus.FAILED):
                continue
            if trade.trade_type == TradeType.BUY:
                total_bought += trade.quantity
                total_buy_cost += trade.total_cost
                current_quantity += trade.quantity
            else:
                total_sold += trade.quantity
                total_sell_proceeds += trade.total_cost
                current_quantity -= trade.quantity

        avg_cost = total_buy_cost / total_bought if total_bought > 0 else 0

        realized_pnl = total_sell_proceeds - (avg_cost * total_sold) if total_sold > 0 else 0
        unrealized_pnl = current_quantity * (current_price - avg_cost) if current_quantity > 0 else 0

        return {
            "realized_pnl": realized_pnl,
            "unrealized_pnl": unrealized_pnl,
            "total_pnl": realized_pnl + unrealized_pnl,
            "current_quantity": current_quantity,
            "average_cost": avg_cost,
        }

    def _validate_trade(self, trade: Trade, portfolio: Portfolio, bond: Bond) -> None:
        """Validate a trade before execution."""
        if trade.status != TradeStatus.PENDING:
            raise ValueError(f"Trade {trade.trade_id} is not in PENDING status")
        if trade.bond_isin != bond.isin:
            raise ValueError("Trade ISIN does not match bond ISIN")
        if bond.is_matured:
            raise ValueError(f"Bond {bond.isin} has already matured")

    def _calculate_settlement_date(self, trade_date: date) -> date:
        """Calculate settlement date (T+N, skipping weekends)."""
        settlement = trade_date
        days_added = 0
        while days_added < self.default_settlement_days:
            settlement += timedelta(days=1)
            if settlement.weekday() < 5:  # Monday=0, Friday=4
                days_added += 1
        return settlement

    def _generate_trade_id(self) -> str:
        """Generate a unique trade ID."""
        return f"TRD-{len(self._trade_history) + 1:06d}"
