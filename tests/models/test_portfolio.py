"""Tests for the Portfolio model."""

import pytest
from datetime import date

from bondmasterpro.models.bond import Bond, BondType, CreditRating
from bondmasterpro.models.portfolio import Portfolio, PortfolioPosition


@pytest.fixture
def corporate_bond():
    return Bond(
        isin="US0378331005",
        name="Corp Bond A",
        bond_type=BondType.CORPORATE,
        face_value=1000.0,
        coupon_rate=0.05,
        maturity_date=date(2030, 6, 15),
        issue_date=date(2020, 6, 15),
        credit_rating=CreditRating.A,
    )


@pytest.fixture
def govt_bond():
    return Bond(
        isin="US912828ZT60",
        name="US Treasury 3% 2028",
        bond_type=BondType.GOVERNMENT,
        face_value=1000.0,
        coupon_rate=0.03,
        maturity_date=date(2028, 12, 31),
        issue_date=date(2023, 1, 1),
        credit_rating=CreditRating.AAA,
    )


@pytest.fixture
def portfolio(corporate_bond, govt_bond):
    p = Portfolio(name="Test Portfolio", cash_balance=50000.0)
    p.add_position(corporate_bond, 10, 980.0)
    p.add_position(govt_bond, 20, 1020.0)
    return p


class TestPortfolioPositions:
    def test_add_position(self, corporate_bond):
        p = Portfolio(name="Test")
        p.add_position(corporate_bond, 5, 990.0)
        assert corporate_bond.isin in p.positions
        assert p.positions[corporate_bond.isin].quantity == 5

    def test_add_to_existing_position(self, corporate_bond):
        p = Portfolio(name="Test")
        p.add_position(corporate_bond, 5, 990.0)
        p.add_position(corporate_bond, 5, 1010.0)
        assert p.positions[corporate_bond.isin].quantity == 10
        assert p.positions[corporate_bond.isin].average_cost == 1000.0

    def test_remove_partial_position(self, portfolio, corporate_bond):
        portfolio.remove_position(corporate_bond.isin, 5)
        assert portfolio.positions[corporate_bond.isin].quantity == 5

    def test_remove_full_position(self, portfolio, corporate_bond):
        portfolio.remove_position(corporate_bond.isin, 10)
        assert corporate_bond.isin not in portfolio.positions

    def test_remove_nonexistent_position_raises(self, portfolio):
        with pytest.raises(KeyError):
            portfolio.remove_position("DOESNOTEXIST", 1)

    def test_remove_excess_quantity_raises(self, portfolio, corporate_bond):
        with pytest.raises(ValueError, match="Cannot remove"):
            portfolio.remove_position(corporate_bond.isin, 100)


class TestPortfolioMetrics:
    def test_total_market_value(self, portfolio):
        # 10 * 980 + 20 * 1020 + 50000
        expected = 9800 + 20400 + 50000
        assert portfolio.total_market_value == expected

    def test_total_face_value(self, portfolio):
        expected = 10 * 1000 + 20 * 1000
        assert portfolio.total_face_value == expected

    def test_total_annual_income(self, portfolio):
        expected = 10 * 0.05 * 1000 + 20 * 0.03 * 1000
        assert portfolio.total_annual_income == expected

    def test_current_yield(self, portfolio):
        mv = portfolio.total_market_value - portfolio.cash_balance
        expected = portfolio.total_annual_income / mv
        assert abs(portfolio.current_yield - expected) < 1e-10
