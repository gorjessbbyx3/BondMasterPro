"""Tests for the Bond model."""

import pytest
from datetime import date

from bondmasterpro.models.bond import Bond, BondType, CreditRating


@pytest.fixture
def sample_bond():
    return Bond(
        isin="US0378331005",
        name="Test Corp 5% 2030",
        bond_type=BondType.CORPORATE,
        face_value=1000.0,
        coupon_rate=0.05,
        maturity_date=date(2030, 6, 15),
        issue_date=date(2020, 6, 15),
        frequency=2,
        credit_rating=CreditRating.A,
    )


class TestBondCreation:
    def test_create_bond(self, sample_bond):
        assert sample_bond.isin == "US0378331005"
        assert sample_bond.name == "Test Corp 5% 2030"
        assert sample_bond.bond_type == BondType.CORPORATE
        assert sample_bond.face_value == 1000.0
        assert sample_bond.coupon_rate == 0.05

    def test_negative_face_value_raises(self):
        with pytest.raises(ValueError, match="Face value must be positive"):
            Bond(
                isin="US0378331005",
                name="Bad Bond",
                bond_type=BondType.CORPORATE,
                face_value=-100,
                coupon_rate=0.05,
                maturity_date=date(2030, 1, 1),
                issue_date=date(2020, 1, 1),
            )

    def test_negative_coupon_rate_raises(self):
        with pytest.raises(ValueError, match="Coupon rate cannot be negative"):
            Bond(
                isin="US0378331005",
                name="Bad Bond",
                bond_type=BondType.CORPORATE,
                face_value=1000,
                coupon_rate=-0.01,
                maturity_date=date(2030, 1, 1),
                issue_date=date(2020, 1, 1),
            )

    def test_maturity_before_issue_raises(self):
        with pytest.raises(ValueError, match="Maturity date must be after issue date"):
            Bond(
                isin="US0378331005",
                name="Bad Bond",
                bond_type=BondType.CORPORATE,
                face_value=1000,
                coupon_rate=0.05,
                maturity_date=date(2019, 1, 1),
                issue_date=date(2020, 1, 1),
            )


class TestBondProperties:
    def test_coupon_payment(self, sample_bond):
        assert sample_bond.coupon_payment == 25.0  # 1000 * 0.05 / 2

    def test_is_matured_future(self, sample_bond):
        assert sample_bond.is_matured is False

    def test_years_to_maturity(self, sample_bond):
        ytm = sample_bond.years_to_maturity
        assert ytm > 0

    def test_is_investment_grade(self, sample_bond):
        assert sample_bond.is_investment_grade() is True

    def test_remaining_payments(self, sample_bond):
        payments = sample_bond.remaining_payments(date(2025, 1, 1))
        assert payments > 0
