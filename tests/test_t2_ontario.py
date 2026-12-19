# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for Ontario tax (Schedule 500 and Schedule 5's Ontario lines) and T2 line 760 for a
corporation whose only permanent establishment is in Ontario. Fictional figures, worked by
hand in docs/research/ontario.md, section 6.

For a calendar 2026 year the small business deduction rate is 8.3% for the 181 days before
July 1 and 9.3% for the 184 days after, so 32.135 / 365 percent overall (S.O. 2026, c. 2,
Sched. 15, s. 2)."""

from __future__ import annotations

import datetime as dt
import shutil
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.data_files import load_all
from taxeroo.engine import Engine, TaxYear, TraceEntry, Unsupported
from taxeroo.inputs import LossBalance, Schedule2, Schedule4
from taxeroo.prepare import prepare
from taxeroo.render import worksheet_html
from taxeroo.t2.rules import ruleset

ROOT = Path(__file__).resolve().parent.parent
PARAMETERS = load_all(ROOT / "data")
RULES = ruleset()
CALENDAR_2026 = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 12, 31))
#: 8.3% × 181/365 + 9.3% × 184/365, as a fraction.
RATE_2026 = (Decimal("0.083") * 181 + Decimal("0.093") * 184) / 365
TINY = Decimal("1e-18")
BASE: dict[str, object] = {
    "status.ccpc_throughout_year": True,
    "status.associated_or_related": False,
    "status.first_return": False,
    "status.personal_services_business": False,
    "status.taxable_capital_over_10_million": False,
    "status.investment_income_over_50000_last_year": False,
    "status.specified_corporate_income": False,
    "corporation.jurisdiction": "ON",
    "schedule8.classes": (),
    "schedule4": Schedule4((), None),
    "schedule2": Schedule2(Decimal(0), (), None),
    "gifi.2599": Decimal(250000),
    "gifi.8299": Decimal(400000),
}


def engine(
    net_income: str, year: TaxYear = CALENDAR_2026, changes: dict[str, object] | None = None
) -> Engine:
    facts = {**BASE, "gifi.9999": Decimal(net_income), **(changes or {})}
    return Engine(RULES, year, facts, PARAMETERS)


def amount(e: Engine, rule: str) -> Decimal:
    value = e.evaluate(rule)
    assert isinstance(value, Decimal), (rule, value)
    return value


def test_parameters_are_the_statutory_rates() -> None:
    basic = PARAMETERS["ca-on/basic_rate"].values
    assert [(v.effective, v.value) for v in basic] == [(dt.date(2011, 7, 1), Decimal("0.115"))]
    sbd = PARAMETERS["ca-on/small_business_deduction_rate"].values
    assert [(v.effective, v.value) for v in sbd] == [
        (dt.date(2020, 1, 1), Decimal("0.083")),
        (dt.date(2026, 7, 1), Decimal("0.093")),
    ]
    assert PARAMETERS["ca-on/business_limit"].values[-1].value == Decimal(500000)


def test_income_within_the_business_limit() -> None:
    """77,440, all eligible: basic tax 8,905.60; deduction 77,440 × 32.135/365 % = 6,817.90;
    Ontario tax 2,087.70."""
    e = engine("77440")
    assert amount(e, "on.taxable_income") == Decimal(77440)
    assert amount(e, "on.basic_tax") == Decimal("8905.600")
    assert amount(e, "on.business_limit") == Decimal(500000)
    assert amount(e, "on.amount_2h") == Decimal(77440)
    assert amount(e, "on.domestic_factor") == Decimal(1)
    assert amount(e, "on.small_business_income") == Decimal(77440)
    deduction = amount(e, "on.small_business_deduction")
    assert abs(deduction - Decimal(77440) * RATE_2026) < TINY
    assert round(deduction, 2) == Decimal("6817.90")
    assert round(amount(e, "on.tax"), 2) == Decimal("2087.70")
    assert amount(e, "t2.line_760") == amount(e, "on.tax")


def test_income_above_the_business_limit() -> None:
    """600,000: basic tax 69,000; deduction on 500,000 = 44,020.55; Ontario tax 24,979.45,
    the same as 500,000 at the lower rates (3.2% then 2.2%, by days) plus 100,000 at 11.5%."""
    e = engine("600000")
    assert amount(e, "on.basic_tax") == Decimal(69000)
    assert amount(e, "on.small_business_income") == Decimal(500000)
    tax = amount(e, "on.tax")
    assert round(tax, 2) == Decimal("24979.45")
    lower = (Decimal("0.032") * 181 + Decimal("0.022") * 184) / 365
    dual_rates = Decimal(500000) * lower + Decimal(100000) * Decimal("0.115")
    assert abs(tax - dual_rates) < TINY


def test_the_deduction_is_split_by_days_at_july_1_2026() -> None:
    """The trace shows the two rates and the days each was in effect."""
    e = engine("77440")
    e.evaluate("on.small_business_deduction")
    entry: TraceEntry = next(t for t in e.trace() if t.rule == "on.small_business_deduction")
    (use,) = entry.parameters_used
    assert use.key == "ca-on/small_business_deduction_rate"
    assert [(s.value, s.days) for s in use.segments] == [
        (Decimal("0.083"), 181),
        (Decimal("0.093"), 184),
    ]


def test_a_fiscal_year_straddling_july_1_2026() -> None:
    """October 1, 2025 to September 30, 2026: 273 days at 8.3% and 92 at 9.3%."""
    year = TaxYear(dt.date(2025, 10, 1), dt.date(2026, 9, 30))
    e = engine("100000", year)
    rate = (Decimal("0.083") * 273 + Decimal("0.093") * 92) / 365
    assert abs(amount(e, "on.small_business_deduction") - Decimal(100000) * rate) < TINY
    assert round(amount(e, "on.tax"), 2) == Decimal("2947.95")  # 11,500 − 8,552.05


def test_a_short_year_after_june_2026() -> None:
    """July 1 to December 31, 2026 (184 days, shorter than 51 weeks): line 410 is prorated
    to 500,000 × 184/365 = 252,054.79, all at 9.3%. Income 300,000: basic tax 34,500,
    deduction 23,441.10, Ontario tax 11,058.90 (2.2% of 252,054.79 + 11.5% of 47,945.21)."""
    year = TaxYear(dt.date(2026, 7, 1), dt.date(2026, 12, 31))
    e = engine("300000", year)
    limit = Decimal(500000) * 184 / 365
    assert abs(amount(e, "on.business_limit") - limit) < TINY
    assert abs(amount(e, "on.small_business_income") - limit) < TINY
    assert round(amount(e, "on.small_business_deduction"), 2) == Decimal("23441.10")
    tax = amount(e, "on.tax")
    assert abs(tax - (limit * Decimal("0.022") + (300000 - limit) * Decimal("0.115"))) < TINY
    assert round(tax, 2) == Decimal("11058.90")


def test_passive_income_does_not_reduce_the_ontario_limit() -> None:
    """Ontario's limit starts from line 410, not 428, so the federal passive income reduction
    (unsupported here) doesn't reach it."""
    e = engine("77440", changes={"status.investment_income_over_50000_last_year": True})
    assert isinstance(e.evaluate("t2.line_422"), Unsupported)
    assert amount(e, "on.business_limit") == Decimal(500000)
    assert round(amount(e, "on.tax"), 2) == Decimal("2087.70")


def test_taxable_capital_over_10_million_is_unsupported() -> None:
    e = engine("77440", changes={"status.taxable_capital_over_10_million": True})
    value = e.evaluate("on.tax")
    assert isinstance(value, Unsupported)
    assert "taxable capital" in value.reason


def test_a_loss_gives_no_ontario_tax() -> None:
    e = engine("-5000")
    assert amount(e, "on.domestic_factor") == Decimal(0)
    assert amount(e, "on.small_business_income") == Decimal(0)
    assert amount(e, "t2.line_760") == Decimal(0)


def test_losses_carried_forward_reduce_ontario_taxable_income() -> None:
    """77,440 less 50,000 of losses brought forward: line 360 = 27,440, which caps the
    Ontario small business income (through line 405 and amount 2K)."""
    losses = Schedule4((LossBalance(dt.date(2024, 12, 31), Decimal(50000)),), None)
    e = engine("77440", changes={"schedule4": losses})
    assert amount(e, "t2.line_400") == Decimal(77440)
    assert amount(e, "on.taxable_income") == Decimal(27440)
    assert amount(e, "on.small_business_income") == Decimal(27440)
    assert amount(e, "on.basic_tax") == Decimal("3155.600")


@pytest.mark.parametrize(
    ("assets", "revenue", "refused"),
    [
        ("50000000", "100000000", True),
        ("49999999", "100000000", False),
        ("50000000", "99999999", False),
    ],
)
def test_corporate_minimum_tax_thresholds(assets: str, revenue: str, refused: bool) -> None:
    """Both thresholds must be reached: total assets of $50 million or more and total revenue
    of $100 million or more (CRA, Ontario corporate minimum tax)."""
    e = engine("77440", changes={"gifi.2599": Decimal(assets), "gifi.8299": Decimal(revenue)})
    value = e.evaluate("on.tax")
    assert isinstance(value, Unsupported) is refused
    if refused:
        assert isinstance(value, Unsupported)
        assert "minimum tax" in value.reason


def test_only_a_ccpc_claims_the_ontario_deduction() -> None:
    e = engine("77440", changes={"status.ccpc_throughout_year": False})
    assert isinstance(e.evaluate("on.small_business_deduction"), Unsupported)


@pytest.mark.parametrize("jurisdiction", ["NU", "NT"])
def test_ontario_tax_does_not_apply_elsewhere(jurisdiction: str) -> None:
    e = engine("77440", changes={"corporation.jurisdiction": jurisdiction})
    value = e.evaluate("on.tax")
    assert isinstance(value, Unsupported)
    assert f"the jurisdiction is {jurisdiction}" in value.reason
    assert isinstance(e.evaluate("nu.tax" if jurisdiction == "NU" else "nt.tax"), Decimal)


@pytest.mark.parametrize("income", ["0.01", "77440", "499999.99", "500000", "500000.01"])
def test_combined_rate_within_the_limit(income: str) -> None:
    """Up to the business limit, federal (9%) plus Ontario (11.5% − 32.135/365 %) tax is
    the combined small business rate for 2026."""
    e = engine(income)
    taxable = Decimal(income)
    eligible = min(taxable, Decimal(500000))
    federal, ontario = amount(e, "t2.line_700"), amount(e, "t2.line_760")
    expected = eligible * (Decimal("0.09") + Decimal("0.115") - RATE_2026) + (
        taxable - eligible
    ) * (Decimal("0.15") + Decimal("0.115"))
    assert abs(federal + ontario - expected) < TINY


def test_an_ontario_return_end_to_end(tmp_path: Path) -> None:
    """The nunavut-services example moved to Ontario: the federal figures don't change,
    Ontario tax is 2,087.70, and the balance owing is 6,969.60 + 2,087.70 − 6,000 of
    instalments = 3,057.30."""
    example = ROOT / "examples" / "nunavut-services"
    for name in ("return.toml", "trial-balance.csv"):
        shutil.copy(example / name, tmp_path / name)
    text = (tmp_path / "return.toml").read_text(encoding="utf-8")
    (tmp_path / "return.toml").write_text(
        text.replace('jurisdiction = "NU"', 'jurisdiction = "ON"'), encoding="utf-8"
    )
    prepared = prepare(tmp_path / "return.toml", tmp_path / "trial-balance.csv")
    assert prepared.scope_problems == ()
    assert prepared.missing_inputs == ()
    values = {t.rule: t.value for t in prepared.trace}
    assert values["t2.line_700"] == Decimal("6969.60")
    assert isinstance(values["t2.line_760"], Decimal)
    assert round(values["t2.line_760"], 2) == Decimal("2087.70")
    balance = values["t2.balance"]
    assert isinstance(balance, Decimal)
    assert round(balance, 2) == Decimal("3057.30")
    labels = [line.label for line in prepared.t2]
    assert labels[labels.index("710") + 1 : labels.index("760")] == [
        "Sch. 500, 1A",
        "Sch. 5, 270",
        "Sch. 500, 2E",
        "Sch. 500, 2G",
        "Sch. 500, 2H",
        "Sch. 500, 2I",
        "Sch. 500, 2L",
        "Sch. 5, 402",
        "Sch. 5, 290",
    ]
    html = worksheet_html(prepared)
    assert "Net Ontario tax payable" in html
    assert "co-operative education tax credit" in html
