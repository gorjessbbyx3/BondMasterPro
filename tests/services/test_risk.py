"""Tests for the RiskAnalysisService."""

import pytest
from datetime import date

from bondmasterpro.models.bond import Bond, BondType
from bondmasterpro.services.risk import RiskAnalysisService


@pytest.fixture
def bond_5pct():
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


class TestDuration:
    def test_macaulay_duration_positive(self, bond_5pct):
        dur = RiskAnalysisService.macaulay_duration(bond_5pct, 0.05, date(2025, 1, 1))
        assert dur > 0

    def test_macaulay_duration_less_than_maturity(self, bond_5pct):
        dur = RiskAnalysisService.macaulay_duration(bond_5pct, 0.05, date(2025, 1, 1))
        years_to_mat = (date(2030, 6, 15) - date(2025, 1, 1)).days / 365.25
        assert dur < years_to_mat

    def test_modified_duration_less_than_macaulay(self, bond_5pct):
        mac = RiskAnalysisService.macaulay_duration(bond_5pct, 0.05, date(2025, 1, 1))
        mod = RiskAnalysisService.modified_duration(bond_5pct, 0.05, date(2025, 1, 1))
        assert mod < mac


class TestConvexity:
    def test_convexity_positive(self, bond_5pct):
        conv = RiskAnalysisService.convexity(bond_5pct, 0.05, date(2025, 1, 1))
        assert conv > 0
