"""Tests for the BondPricingService."""

import pytest
from datetime import date

from bondmasterpro.models.bond import Bond, BondType
from bondmasterpro.services.pricing import BondPricingService


@pytest.fixture
def simple_bond():
    return Bond(
        isin="US0378331005",
        name="Test Bond 5% 2030",
        bond_type=BondType.CORPORATE,
        face_value=1000.0,
        coupon_rate=0.05,
        maturity_date=date(2030, 6, 15),
        issue_date=date(2020, 6, 15),
        frequency=2,
    )


@pytest.fixture
def zero_coupon_bond():
    return Bond(
        isin="US912828ZT60",
        name="Zero Coupon 2028",
        bond_type=BondType.ZERO_COUPON,
        face_value=1000.0,
        coupon_rate=0.0,
        maturity_date=date(2028, 12, 31),
        issue_date=date(2023, 1, 1),
        frequency=2,
    )


class TestPresentValue:
    def test_par_bond(self):
        """A bond priced at par has coupon rate equal to YTM."""
        price = BondPricingService.present_value(
            face_value=1000, coupon_rate=0.06, ytm=0.06, periods=10, frequency=2
        )
        assert abs(price - 1000.0) < 0.01

    def test_premium_bond(self):
        """Bond with coupon > YTM trades at premium."""
        price = BondPricingService.present_value(
            face_value=1000, coupon_rate=0.08, ytm=0.06, periods=10, frequency=2
        )
        assert price > 1000

    def test_discount_bond(self):
        """Bond with coupon < YTM trades at discount."""
        price = BondPricingService.present_value(
            face_value=1000, coupon_rate=0.04, ytm=0.06, periods=10, frequency=2
        )
        assert price < 1000

    def test_zero_yield(self):
        """When YTM is 0, price = sum of all coupons + face value."""
        price = BondPricingService.present_value(
            face_value=1000, coupon_rate=0.05, ytm=0.0, periods=10, frequency=2
        )
        expected = 25 * 10 + 1000  # 10 coupons of 25 + face value
        assert abs(price - expected) < 0.01

    def test_matured_bond(self):
        """A matured bond (0 periods) returns face value."""
        price = BondPricingService.present_value(
            face_value=1000, coupon_rate=0.05, ytm=0.06, periods=0, frequency=2
        )
        assert price == 1000


class TestCurrentYield:
    def test_current_yield(self, simple_bond):
        cy = BondPricingService.current_yield(simple_bond, 950.0)
        expected = (1000 * 0.05) / 950.0
        assert abs(cy - expected) < 1e-10

    def test_current_yield_negative_price_raises(self, simple_bond):
        with pytest.raises(ValueError, match="Market price must be positive"):
            BondPricingService.current_yield(simple_bond, -100)


class TestYieldToMaturity:
    def test_ytm_at_par(self, simple_bond):
        """YTM of a par bond should approximately equal the coupon rate."""
        price = BondPricingService.price_bond(simple_bond, 0.05, date(2025, 1, 1))
        ytm = BondPricingService.yield_to_maturity(
            simple_bond, price, settlement_date=date(2025, 1, 1)
        )
        assert abs(ytm - 0.05) < 0.001

    def test_ytm_negative_price_raises(self, simple_bond):
        with pytest.raises(ValueError, match="Market price must be positive"):
            BondPricingService.yield_to_maturity(simple_bond, -100)
