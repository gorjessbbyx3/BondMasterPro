"""Risk analysis service for bonds and portfolios."""

import math
from datetime import date
from typing import Dict, List, Optional, Tuple

from bondmasterpro.models.bond import Bond, CreditRating
from bondmasterpro.models.portfolio import Portfolio
from bondmasterpro.services.pricing import BondPricingService


class RiskAnalysisService:
    """Service for calculating bond and portfolio risk metrics."""

    @staticmethod
    def macaulay_duration(bond: Bond, ytm: float, settlement_date: Optional[date] = None) -> float:
        """Calculate Macaulay duration of a bond.

        Macaulay duration measures the weighted average time until a bond's
        cash flows are received.
        """
        periods = bond.remaining_payments(settlement_date)
        coupon = bond.face_value * bond.coupon_rate / bond.frequency
        rate = ytm / bond.frequency

        if rate == 0:
            numerator = sum(t * coupon for t in range(1, periods + 1))
            numerator += periods * bond.face_value
            denominator = coupon * periods + bond.face_value
            return numerator / denominator / bond.frequency

        numerator = 0.0
        denominator = 0.0
        for t in range(1, periods + 1):
            pv_cf = coupon / (1 + rate) ** t
            numerator += t * pv_cf
            denominator += pv_cf

        # Add face value at maturity
        pv_face = bond.face_value / (1 + rate) ** periods
        numerator += periods * pv_face
        denominator += pv_face

        return numerator / denominator / bond.frequency

    @staticmethod
    def modified_duration(bond: Bond, ytm: float, settlement_date: Optional[date] = None) -> float:
        """Calculate modified duration of a bond.

        Modified duration measures the percentage change in price for a
        1% change in yield.
        """
        mac_dur = RiskAnalysisService.macaulay_duration(bond, ytm, settlement_date)
        return mac_dur / (1 + ytm / bond.frequency)

    @staticmethod
    def convexity(bond: Bond, ytm: float, settlement_date: Optional[date] = None) -> float:
        """Calculate the convexity of a bond.

        Convexity measures the curvature of the price-yield relationship.
        """
        periods = bond.remaining_payments(settlement_date)
        coupon = bond.face_value * bond.coupon_rate / bond.frequency
        rate = ytm / bond.frequency
        price = BondPricingService.present_value(
            bond.face_value, bond.coupon_rate, ytm, periods, bond.frequency
        )

        if price == 0:
            return 0.0

        convex = 0.0
        for t in range(1, periods + 1):
            pv_cf = coupon / (1 + rate) ** t
            convex += t * (t + 1) * pv_cf

        pv_face = bond.face_value / (1 + rate) ** periods
        convex += periods * (periods + 1) * pv_face

        return convex / (price * (1 + rate) ** 2 * bond.frequency**2)

    @staticmethod
    def price_change_estimate(
        bond: Bond,
        ytm: float,
        yield_change: float,
        settlement_date: Optional[date] = None,
    ) -> float:
        """Estimate price change using duration and convexity.

        Returns the estimated percentage price change for a given yield change.
        """
        mod_dur = RiskAnalysisService.modified_duration(bond, ytm, settlement_date)
        conv = RiskAnalysisService.convexity(bond, ytm, settlement_date)

        duration_effect = -mod_dur * yield_change
        convexity_effect = 0.5 * conv * yield_change**2

        return duration_effect + convexity_effect

    @staticmethod
    def value_at_risk(
        portfolio: Portfolio,
        yields: Dict[str, float],
        confidence_level: float = 0.95,
        yield_volatility: float = 0.01,
    ) -> float:
        """Calculate parametric Value at Risk for a bond portfolio.

        Uses duration-based approximation.
        """
        if confidence_level <= 0 or confidence_level >= 1:
            raise ValueError("Confidence level must be between 0 and 1")

        # Z-score for the confidence level
        z_scores = {0.90: 1.282, 0.95: 1.645, 0.99: 2.326}
        z = z_scores.get(confidence_level)
        if z is None:
            # Approximate using normal distribution
            z = math.sqrt(2) * _erfinv(2 * confidence_level - 1)

        total_risk = 0.0
        for isin, pos in portfolio.positions.items():
            ytm = yields.get(isin, 0.05)
            mod_dur = RiskAnalysisService.modified_duration(pos.bond, ytm)
            position_value = pos.market_value
            position_risk = position_value * mod_dur * yield_volatility
            total_risk += position_risk**2

        return z * math.sqrt(total_risk)

    @staticmethod
    def credit_risk_exposure(portfolio: Portfolio) -> Dict[str, float]:
        """Analyze credit risk exposure by rating category."""
        total = portfolio.total_market_value - portfolio.cash_balance
        if total == 0:
            return {}

        exposure: Dict[str, float] = {}
        for pos in portfolio.positions.values():
            rating = (
                pos.bond.credit_rating.value
                if pos.bond.credit_rating
                else "Unrated"
            )
            exposure[rating] = exposure.get(rating, 0.0) + pos.market_value

        return {k: v / total for k, v in exposure.items()}

    @staticmethod
    def spread_duration(
        bond: Bond,
        ytm: float,
        benchmark_yield: float,
        settlement_date: Optional[date] = None,
    ) -> float:
        """Calculate spread duration - sensitivity to credit spread changes."""
        spread = ytm - benchmark_yield
        mod_dur = RiskAnalysisService.modified_duration(bond, ytm, settlement_date)
        return mod_dur  # For fixed-rate bonds, spread duration ≈ modified duration

    @staticmethod
    def key_rate_durations(
        bond: Bond,
        ytm: float,
        key_rates: List[float] = None,
        shift: float = 0.0001,
        settlement_date: Optional[date] = None,
    ) -> Dict[float, float]:
        """Calculate key rate durations for specified tenors.

        Key rate durations measure sensitivity to shifts at specific
        points on the yield curve.
        """
        if key_rates is None:
            key_rates = [1, 2, 3, 5, 7, 10, 20, 30]

        periods = bond.remaining_payments(settlement_date)
        base_price = BondPricingService.present_value(
            bond.face_value, bond.coupon_rate, ytm, periods, bond.frequency
        )

        krd: Dict[float, float] = {}
        for kr in key_rates:
            shifted_price = BondPricingService.present_value(
                bond.face_value, bond.coupon_rate, ytm + shift, periods, bond.frequency
            )
            krd[kr] = -(shifted_price - base_price) / (base_price * shift)

        return krd

    @staticmethod
    def scenario_analysis(
        portfolio: Portfolio,
        yields: Dict[str, float],
        yield_shifts: List[float],
    ) -> List[Tuple[float, float, float]]:
        """Run scenario analysis on portfolio for various yield shifts.

        Returns list of (shift, portfolio_value, pct_change) tuples.
        """
        base_value = portfolio.total_market_value
        results = []

        for shift in yield_shifts:
            shifted_value = 0.0
            for isin, pos in portfolio.positions.items():
                ytm = yields.get(isin, 0.05)
                new_ytm = ytm + shift
                periods = pos.bond.remaining_payments()
                price = BondPricingService.present_value(
                    pos.bond.face_value,
                    pos.bond.coupon_rate,
                    new_ytm,
                    periods,
                    pos.bond.frequency,
                )
                shifted_value += price * pos.quantity

            shifted_value += portfolio.cash_balance
            pct_change = (shifted_value - base_value) / base_value if base_value else 0
            results.append((shift, shifted_value, pct_change))

        return results


def _erfinv(x: float) -> float:
    """Approximate inverse error function."""
    a = 0.147
    ln_part = math.log(1 - x**2)
    first = 2 / (math.pi * a) + ln_part / 2
    sign = 1 if x >= 0 else -1
    return sign * math.sqrt(math.sqrt(first**2 - ln_part / a) - first)
