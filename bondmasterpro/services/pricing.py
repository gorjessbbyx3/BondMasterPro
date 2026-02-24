"""Bond pricing and yield calculation service."""

import math
from datetime import date
from typing import List, Optional

from bondmasterpro.models.bond import Bond


class BondPricingService:
    """Service for bond valuation and yield calculations."""

    @staticmethod
    def present_value(
        face_value: float,
        coupon_rate: float,
        ytm: float,
        periods: int,
        frequency: int = 2,
    ) -> float:
        """Calculate the present value (clean price) of a bond.

        Args:
            face_value: Par/face value of the bond.
            coupon_rate: Annual coupon rate (e.g., 0.05 for 5%).
            ytm: Yield to maturity (annual, e.g., 0.06 for 6%).
            periods: Number of remaining coupon periods.
            frequency: Coupon payments per year.

        Returns:
            The present value (price) of the bond.
        """
        if periods <= 0:
            return face_value

        coupon = face_value * coupon_rate / frequency
        rate = ytm / frequency

        if rate == 0:
            return coupon * periods + face_value

        pv_coupons = coupon * (1 - (1 + rate) ** -periods) / rate
        pv_face = face_value / (1 + rate) ** periods

        return pv_coupons + pv_face

    @staticmethod
    def price_bond(bond: Bond, ytm: float, settlement_date: Optional[date] = None) -> float:
        """Price a bond given its yield to maturity."""
        periods = bond.remaining_payments(settlement_date)
        return BondPricingService.present_value(
            bond.face_value, bond.coupon_rate, ytm, periods, bond.frequency
        )

    @staticmethod
    def current_yield(bond: Bond, market_price: float) -> float:
        """Calculate the current yield of a bond."""
        if market_price <= 0:
            raise ValueError("Market price must be positive")
        annual_coupon = bond.face_value * bond.coupon_rate
        return annual_coupon / market_price

    @staticmethod
    def yield_to_maturity(
        bond: Bond,
        market_price: float,
        settlement_date: Optional[date] = None,
        tolerance: float = 1e-8,
        max_iterations: int = 1000,
    ) -> float:
        """Calculate yield to maturity using Newton-Raphson method.

        Args:
            bond: The bond to calculate YTM for.
            market_price: Current market price of the bond.
            settlement_date: Settlement date (defaults to today).
            tolerance: Convergence tolerance.
            max_iterations: Maximum iterations for convergence.

        Returns:
            The yield to maturity as an annual rate.

        Raises:
            ValueError: If the calculation does not converge.
        """
        if market_price <= 0:
            raise ValueError("Market price must be positive")

        periods = bond.remaining_payments(settlement_date)
        coupon = bond.face_value * bond.coupon_rate / bond.frequency

        # Initial guess based on current yield
        ytm_guess = bond.coupon_rate if market_price >= bond.face_value else 0.1

        for _ in range(max_iterations):
            rate = ytm_guess / bond.frequency

            if abs(rate) < 1e-12:
                price = coupon * periods + bond.face_value
            else:
                pv_coupons = coupon * (1 - (1 + rate) ** -periods) / rate
                pv_face = bond.face_value / (1 + rate) ** periods
                price = pv_coupons + pv_face

            diff = price - market_price

            if abs(diff) < tolerance:
                return ytm_guess

            # Derivative of price with respect to yield
            if abs(rate) < 1e-12:
                dpdy = -coupon * periods * (periods + 1) / (2 * bond.frequency)
            else:
                dpdy = (
                    -coupon
                    / bond.frequency
                    * (
                        periods / ((1 + rate) ** (periods + 1) * rate)
                        - (1 - (1 + rate) ** -periods) / rate**2
                    )
                    - bond.face_value
                    * periods
                    / (bond.frequency * (1 + rate) ** (periods + 1))
                )

            if abs(dpdy) < 1e-15:
                break

            ytm_guess -= diff / dpdy

        raise ValueError(
            f"YTM calculation did not converge after {max_iterations} iterations"
        )

    @staticmethod
    def accrued_interest(
        bond: Bond,
        settlement_date: Optional[date] = None,
    ) -> float:
        """Calculate accrued interest as of the settlement date."""
        if settlement_date is None:
            settlement_date = date.today()

        coupon = bond.face_value * bond.coupon_rate / bond.frequency
        period_days = 365.25 / bond.frequency

        # Simplified: calculate days since last coupon
        days_since_issue = (settlement_date - bond.issue_date).days
        days_in_current_period = days_since_issue % (365.25 / bond.frequency)
        accrual_fraction = days_in_current_period / period_days

        return coupon * accrual_fraction

    @staticmethod
    def dirty_price(bond: Bond, clean_price: float, settlement_date: Optional[date] = None) -> float:
        """Calculate the dirty price (clean price + accrued interest)."""
        ai = BondPricingService.accrued_interest(bond, settlement_date)
        return clean_price + ai

    @staticmethod
    def discount_margin(
        bond: Bond,
        market_price: float,
        reference_rate: float,
        settlement_date: Optional[date] = None,
    ) -> float:
        """Calculate the discount margin for floating rate bonds.

        The discount margin is the spread over the reference rate that equates
        the present value of expected cash flows to the market price.
        """
        periods = bond.remaining_payments(settlement_date)
        coupon = bond.face_value * (reference_rate + bond.coupon_rate) / bond.frequency

        low, high = -0.05, 0.50
        for _ in range(200):
            mid = (low + high) / 2
            rate = (reference_rate + mid) / bond.frequency
            if rate <= -1:
                low = mid
                continue
            pv = sum(coupon / (1 + rate) ** i for i in range(1, periods + 1))
            pv += bond.face_value / (1 + rate) ** periods
            if pv > market_price:
                low = mid
            else:
                high = mid
            if abs(high - low) < 1e-8:
                break
        return (low + high) / 2
