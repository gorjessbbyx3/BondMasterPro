"""Portfolio model for managing collections of bonds."""

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional, Tuple

from bondmasterpro.models.bond import Bond, BondType


@dataclass
class PortfolioPosition:
    """A position in a specific bond within a portfolio."""

    bond: Bond
    quantity: int
    average_cost: float

    @property
    def market_value(self) -> float:
        """Calculate market value based on average cost."""
        return self.quantity * self.average_cost

    @property
    def face_value_total(self) -> float:
        """Total face value of the position."""
        return self.quantity * self.bond.face_value

    @property
    def annual_income(self) -> float:
        """Annual coupon income from this position."""
        return self.quantity * self.bond.coupon_rate * self.bond.face_value


@dataclass
class Portfolio:
    """A collection of bond positions."""

    name: str
    positions: Dict[str, PortfolioPosition] = field(default_factory=dict)
    cash_balance: float = 0.0

    def add_position(self, bond: Bond, quantity: int, cost_per_bond: float) -> None:
        """Add or increase a position in a bond."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        if cost_per_bond <= 0:
            raise ValueError("Cost per bond must be positive")

        if bond.isin in self.positions:
            existing = self.positions[bond.isin]
            total_cost = (
                existing.quantity * existing.average_cost
                + quantity * cost_per_bond
            )
            new_quantity = existing.quantity + quantity
            existing.quantity = new_quantity
            existing.average_cost = total_cost / new_quantity
        else:
            self.positions[bond.isin] = PortfolioPosition(
                bond=bond, quantity=quantity, average_cost=cost_per_bond
            )

    def remove_position(self, isin: str, quantity: int) -> None:
        """Remove or reduce a position in a bond."""
        if isin not in self.positions:
            raise KeyError(f"No position found for ISIN {isin}")
        if quantity <= 0:
            raise ValueError("Quantity must be positive")

        position = self.positions[isin]
        if quantity > position.quantity:
            raise ValueError(
                f"Cannot remove {quantity} bonds; only {position.quantity} held"
            )
        if quantity == position.quantity:
            del self.positions[isin]
        else:
            position.quantity -= quantity

    @property
    def total_market_value(self) -> float:
        """Total market value of all positions plus cash."""
        return sum(p.market_value for p in self.positions.values()) + self.cash_balance

    @property
    def total_face_value(self) -> float:
        """Total face value of all bond positions."""
        return sum(p.face_value_total for p in self.positions.values())

    @property
    def total_annual_income(self) -> float:
        """Total annual coupon income from all positions."""
        return sum(p.annual_income for p in self.positions.values())

    @property
    def current_yield(self) -> float:
        """Portfolio-level current yield."""
        mv = self.total_market_value - self.cash_balance
        if mv == 0:
            return 0.0
        return self.total_annual_income / mv

    def allocation_by_type(self) -> Dict[BondType, float]:
        """Calculate portfolio allocation percentages by bond type."""
        total = self.total_market_value - self.cash_balance
        if total == 0:
            return {}
        allocation: Dict[BondType, float] = {}
        for pos in self.positions.values():
            bt = pos.bond.bond_type
            allocation[bt] = allocation.get(bt, 0.0) + pos.market_value
        return {k: v / total for k, v in allocation.items()}

    def allocation_by_rating(self) -> Dict[str, float]:
        """Calculate portfolio allocation percentages by credit rating."""
        total = self.total_market_value - self.cash_balance
        if total == 0:
            return {}
        allocation: Dict[str, float] = {}
        for pos in self.positions.values():
            rating = (
                pos.bond.credit_rating.value
                if pos.bond.credit_rating
                else "Unrated"
            )
            allocation[rating] = allocation.get(rating, 0.0) + pos.market_value
        return {k: v / total for k, v in allocation.items()}

    def get_maturity_schedule(self) -> List[Tuple[date, str, float]]:
        """Get a sorted list of upcoming maturities."""
        schedule = []
        for pos in self.positions.values():
            if not pos.bond.is_matured:
                schedule.append(
                    (pos.bond.maturity_date, pos.bond.isin, pos.face_value_total)
                )
        return sorted(schedule, key=lambda x: x[0])

    def concentration_risk(self, max_single_position_pct: float = 0.25) -> List[str]:
        """Identify positions exceeding concentration limits."""
        total = self.total_market_value - self.cash_balance
        if total == 0:
            return []
        warnings = []
        for isin, pos in self.positions.items():
            pct = pos.market_value / total
            if pct > max_single_position_pct:
                warnings.append(
                    f"{pos.bond.name} ({isin}): {pct:.1%} exceeds "
                    f"{max_single_position_pct:.1%} limit"
                )
        return warnings
