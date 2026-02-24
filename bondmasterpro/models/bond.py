"""Bond model representing fixed-income securities."""

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Optional


class BondType(Enum):
    GOVERNMENT = "government"
    CORPORATE = "corporate"
    MUNICIPAL = "municipal"
    ZERO_COUPON = "zero_coupon"
    FLOATING_RATE = "floating_rate"


class CreditRating(Enum):
    AAA = "AAA"
    AA = "AA"
    A = "A"
    BBB = "BBB"
    BB = "BB"
    B = "B"
    CCC = "CCC"
    D = "D"


@dataclass
class Bond:
    """Represents a fixed-income bond security."""

    isin: str
    name: str
    bond_type: BondType
    face_value: float
    coupon_rate: float
    maturity_date: date
    issue_date: date
    frequency: int = 2  # semi-annual by default
    credit_rating: Optional[CreditRating] = None
    callable: bool = False
    call_date: Optional[date] = None
    call_price: Optional[float] = None
    currency: str = "USD"
    day_count_convention: str = "30/360"

    def __post_init__(self):
        if self.face_value <= 0:
            raise ValueError("Face value must be positive")
        if self.coupon_rate < 0:
            raise ValueError("Coupon rate cannot be negative")
        if self.maturity_date <= self.issue_date:
            raise ValueError("Maturity date must be after issue date")
        if self.frequency not in (1, 2, 4, 12):
            raise ValueError("Frequency must be 1, 2, 4, or 12")
        if self.callable and self.call_date is None:
            raise ValueError("Callable bonds must have a call date")
        if self.callable and self.call_price is None:
            raise ValueError("Callable bonds must have a call price")

    @property
    def coupon_payment(self) -> float:
        """Calculate the periodic coupon payment."""
        return self.face_value * self.coupon_rate / self.frequency

    @property
    def is_matured(self) -> bool:
        """Check if the bond has matured."""
        return date.today() >= self.maturity_date

    @property
    def years_to_maturity(self) -> float:
        """Calculate years remaining to maturity from today."""
        delta = self.maturity_date - date.today()
        return delta.days / 365.25

    def remaining_payments(self, settlement_date: Optional[date] = None) -> int:
        """Calculate the number of remaining coupon payments."""
        if settlement_date is None:
            settlement_date = date.today()
        if settlement_date >= self.maturity_date:
            return 0
        delta = self.maturity_date - settlement_date
        years = delta.days / 365.25
        return max(1, int(years * self.frequency))

    def is_investment_grade(self) -> bool:
        """Check if the bond is investment grade (BBB or above)."""
        if self.credit_rating is None:
            return False
        investment_grade = {
            CreditRating.AAA, CreditRating.AA,
            CreditRating.A, CreditRating.BBB,
        }
        return self.credit_rating in investment_grade
