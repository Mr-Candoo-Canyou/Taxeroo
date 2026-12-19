# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for taxable income, the small business deduction and federal Part I tax.

Besides hand-worked figures, the main test is the CRA's own statement of the net rates:
"The basic rate of Part I (Part 1) tax is 38% of your taxable income, 28% after the federal
tax abatement", "After the general tax reduction, the net tax rate is 15%", and with the
small business deduction "the net tax rate is 9%" (Corporation tax rates,
https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-tax-rates.html,
modified 2026-10-21). So for the MVP profile, line 700 = 9% of the income eligible for the
SBD + 15% of the rest of taxable income.
"""

from __future__ import annotations

import datetime as dt
import random
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.data_files import load_all
from taxeroo.engine import Engine, EngineError, TaxYear, Unsupported
from taxeroo.inputs import Schedule2, Schedule4
from taxeroo.t2.rules import ruleset

DATA = Path(__file__).resolve().parent.parent / "data"
PARAMETERS = load_all(DATA)
RULES = ruleset()
CALENDAR_2026 = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 12, 31))
STATUS = {
    "status.ccpc_throughout_year": True,
    "status.associated_or_related": False,
    "status.first_return": False,
    "status.personal_services_business": False,
    "status.taxable_capital_over_10_million": False,
    "status.investment_income_over_50000_last_year": False,
    "status.specified_corporate_income": False,
}
NO_CCA: dict[str, object] = {
    "schedule8.classes": (),
    "schedule4": Schedule4((), None),
    "schedule2": Schedule2(Decimal(0), (), None),
}


def engine(
    net_income: Decimal, year: TaxYear = CALENDAR_2026, facts: dict[str, object] | None = None
) -> Engine:
    """A return whose net income for tax purposes equals its GIFI net income (no
    Schedule 1 adjustments), so line 300 = ``net_income``."""
    base: dict[str, object] = {"gifi.9999": net_income, **STATUS, **NO_CCA, **(facts or {})}
    return Engine(RULES, year, base, PARAMETERS)


def test_example_figures() -> None:
    """Taxable income 77,440, all eligible for the SBD: tax = 9% of 77,440 = 6,969.60."""
    e = engine(Decimal(77440))
    expected = {
        "t2.line_360": "77440",
        "t2.line_405": "77440",
        "t2.line_410": "500000",
        "t2.line_428": "500000",
        "t2.sbd_base": "77440",
        "t2.line_430": "14713.60",
        "t2.line_550": "29427.20",
        "t2.line_608": "7744.00",
        "t2.line_638": "0",
        "t2.line_700": "6969.60",
    }
    assert {k: e.evaluate(k) for k in expected} == {k: Decimal(v) for k, v in expected.items()}


def test_income_above_the_business_limit() -> None:
    """800,000 of taxable income: 500,000 at 9% (45,000) and 300,000 at 15% (45,000)."""
    e = engine(Decimal(800000))
    assert e.evaluate("t2.line_430") == Decimal(95000)
    assert e.evaluate("t2.line_638") == Decimal(39000)  # 13% of 300,000
    assert e.evaluate("t2.line_700") == Decimal(90000)


def test_short_year_prorates_the_business_limit() -> None:
    """A 181-day year (shorter than 51 weeks): limit = 500,000 x 181 / 365."""
    year = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 6, 30))
    e = engine(Decimal(400000), year)
    limit = Decimal(500000) * 181 / 365
    assert e.evaluate("t2.line_410") == limit
    assert e.evaluate("t2.sbd_base") == limit


def test_a_51_week_year_is_not_prorated() -> None:
    year = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 12, 23))  # 357 days = 51 weeks
    assert engine(Decimal(1), year).evaluate("t2.line_410") == Decimal(500000)
    shorter = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 12, 22))
    prorated = engine(Decimal(1), shorter).evaluate("t2.line_410")
    assert isinstance(prorated, Decimal)
    assert prorated < Decimal(500000)


def test_a_loss_gives_no_tax() -> None:
    e = engine(Decimal(-25000))
    assert e.evaluate("t2.line_360") == 0
    assert e.evaluate("t2.line_700") == 0


@pytest.mark.parametrize(
    ("fact", "value"),
    [
        ("status.associated_or_related", True),
        ("status.taxable_capital_over_10_million", True),
        ("status.investment_income_over_50000_last_year", True),  # line 417
        ("status.specified_corporate_income", True),  # Schedule 7, Part 7
        ("status.ccpc_throughout_year", False),
        ("gifi.8094", Decimal(-100)),  # interest income: not active business income
    ],
)
def test_outside_the_profile_is_unsupported(fact: str, value: object) -> None:
    e = engine(Decimal(100000), facts={fact: value})
    assert isinstance(e.evaluate("t2.line_700"), Unsupported)


def test_tax_years_before_the_confirmed_rates_are_refused() -> None:
    year = TaxYear(dt.date(2024, 7, 1), dt.date(2025, 6, 30))
    with pytest.raises(EngineError, match="earliest date confirmed"):
        engine(Decimal(100000), year).evaluate("t2.line_700")


@pytest.mark.parametrize("seed", range(200))
def test_net_rates_invariant(seed: int) -> None:
    rng = random.Random(seed)
    income = Decimal(rng.randint(-100_000_00, 2_000_000_00)) / 100
    days = rng.choice([365, 366, 357, 356, 300, 181, 30, 1])
    start = dt.date(2025, 1, 1) + dt.timedelta(days=rng.randint(0, 365))
    year = TaxYear(start, start + dt.timedelta(days=days - 1))
    e = engine(income, year)
    taxable = max(income, Decimal(0))
    limit = Decimal(500000) * (Decimal(days) / 365 if days < 357 else 1)
    eligible = min(taxable, limit)
    expected = Decimal("0.09") * eligible + Decimal("0.15") * (taxable - eligible)
    tax = e.evaluate("t2.line_700")
    assert isinstance(tax, Decimal)
    assert abs(tax - expected) < Decimal("1e-15"), (income, days)
