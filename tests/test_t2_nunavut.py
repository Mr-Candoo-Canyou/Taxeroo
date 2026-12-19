# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for Nunavut territorial tax and T2 line 760."""

from __future__ import annotations

import dataclasses
import datetime as dt
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.data_files import DatedValue, Parameter, load_all
from taxeroo.engine import Engine, TaxYear, Unsupported
from taxeroo.inputs import Schedule2, Schedule4
from taxeroo.t2.rules import ruleset

DATA = Path(__file__).resolve().parent.parent / "data"
PARAMETERS = load_all(DATA)
RULES = ruleset()
CALENDAR_2026 = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 12, 31))
BASE: dict[str, object] = {
    "status.ccpc_throughout_year": True,
    "status.associated_or_related": False,
    "status.first_return": False,
    "status.personal_services_business": False,
    "status.taxable_capital_over_10_million": False,
    "status.investment_income_over_50000_last_year": False,
    "status.specified_corporate_income": False,
    "corporation.jurisdiction": "NU",
    "schedule8.classes": (),
    "schedule4": Schedule4((), None),
    "schedule2": Schedule2(Decimal(0), (), None),
}


def engine(
    net_income: Decimal,
    year: TaxYear = CALENDAR_2026,
    parameters: dict[str, Parameter] | None = None,
    changes: dict[str, object] | None = None,
) -> Engine:
    facts = {**BASE, "gifi.9999": net_income, **(changes or {})}
    return Engine(RULES, year, facts, parameters or PARAMETERS)


def test_parameters_are_the_cra_rates() -> None:
    assert PARAMETERS["ca-nu/lower_rate"].values[-1].value == Decimal("0.03")
    assert PARAMETERS["ca-nu/higher_rate"].values[-1].value == Decimal("0.12")
    assert PARAMETERS["ca-nu/lower_rate"].values[0].effective == dt.date(2019, 7, 1)


def test_example_income_all_at_the_lower_rate() -> None:
    """77,440 of taxable income, all eligible for the SBD: 3% = 2,323.20."""
    e = engine(Decimal(77440))
    assert e.evaluate("nu.lower_rate_income") == Decimal(77440)
    assert e.evaluate("nu.higher_rate_income") == Decimal(0)
    assert e.evaluate("t2.line_760") == Decimal("2323.20")


def test_income_above_the_business_limit() -> None:
    """800,000: 3% of 500,000 (15,000) + 12% of 300,000 (36,000) = 51,000."""
    e = engine(Decimal(800000))
    assert e.evaluate("nu.tax_at_lower_rate") == Decimal(15000)
    assert e.evaluate("nu.tax_at_higher_rate") == Decimal(36000)
    assert e.evaluate("t2.line_760") == Decimal(51000)


def test_cra_example_1_method_with_nunavut_rates() -> None:
    """CRA Dual tax rates, Example 1, uses taxable income 90,000 with 78,000 eligible for the
    SBD. A short year gives the same split here: the business limit for a 57-day year is
    500,000 x 57 / 365 = 78,082.19..., so with 90,000 of income, 78,082.19... is at 3% and
    the rest at 12%."""
    year = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 2, 26))  # 57 days
    e = engine(Decimal(90000), year)
    limit = Decimal(500000) * 57 / 365
    assert e.evaluate("nu.lower_rate_income") == limit
    assert e.evaluate("t2.line_760") == limit * Decimal("0.03") + (
        Decimal(90000) - limit
    ) * Decimal("0.12")


def test_a_rate_change_during_the_year_is_prorated_by_days() -> None:
    """With a fictional change from 3% to 2% on 2026-07-01: 181 days at 3% and 184 at 2%."""
    lower = PARAMETERS["ca-nu/lower_rate"]
    change = DatedValue(
        dt.date(2026, 7, 1), Decimal("0.02"), "https://example.org/fictional", "q",
        dt.date(2026, 12, 18),
    )  # fmt: skip
    changed = {**PARAMETERS, "ca-nu/lower_rate": dataclasses.replace(
        lower, values=(*lower.values, change)
    )}  # fmt: skip
    e = engine(Decimal(36500), parameters=changed)
    expected = Decimal(36500) * (Decimal("0.03") * 181 + Decimal("0.02") * 184) / 365
    tax = e.evaluate("nu.tax_at_lower_rate")
    assert isinstance(tax, Decimal)
    assert abs(tax - expected) < Decimal("1e-20")
    assert round(tax, 2) == Decimal("911.00")  # 543 + 368


def test_other_jurisdictions_are_unsupported() -> None:
    e = engine(Decimal(1000), changes={"corporation.jurisdiction": "SK"})
    value = e.evaluate("t2.line_760")
    assert isinstance(value, Unsupported)
    assert "SK" in value.reason


def test_a_loss_gives_no_territorial_tax() -> None:
    assert engine(Decimal(-5000)).evaluate("t2.line_760") == Decimal(0)


@pytest.mark.parametrize("income", ["0.01", "499999.99", "500000", "500000.01", "3000000"])
def test_combined_rate_on_sbd_income_is_12_percent(income: str) -> None:
    """Federal 9% plus Nunavut 3% on SBD income; 15% plus 12% on the rest."""
    e = engine(Decimal(income))
    taxable = Decimal(income)
    eligible = min(taxable, Decimal(500000))
    expected = Decimal("0.12") * eligible + Decimal("0.27") * (taxable - eligible)
    federal, territorial = e.evaluate("t2.line_700"), e.evaluate("t2.line_760")
    assert isinstance(federal, Decimal)
    assert isinstance(territorial, Decimal)
    assert federal + territorial == expected


def test_summary_lines_and_balance() -> None:
    """Example: Part I 6,969.60 + Nunavut 2,323.20 = 9,292.80; instalments 6,000 leave a
    balance owing of 3,292.80."""
    e = engine(Decimal(77440), changes={"payments.instalments": Decimal(6000)})
    assert e.evaluate("t2.line_770") == Decimal("9292.80")
    assert e.evaluate("t2.line_840") == Decimal(6000)
    assert e.evaluate("t2.line_890") == Decimal(6000)
    assert e.evaluate("t2.balance") == Decimal("3292.80")
    refund = engine(Decimal(77440), changes={"payments.instalments": Decimal(10000)})
    assert refund.evaluate("t2.balance") == Decimal("-707.20")
