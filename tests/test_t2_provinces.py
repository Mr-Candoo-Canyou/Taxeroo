# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for British Columbia, Manitoba, New Brunswick and Newfoundland and Labrador tax,
each a lower rate on the federal SBD amount and a higher rate on the rest (CRA provincial
pages, modified 2026-10-28; Corporation tax rates, modified 2026-10-21). Fictional figures,
worked by hand."""

from __future__ import annotations

import datetime as dt
import shutil
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.data_files import load_all
from taxeroo.engine import Engine, TaxYear, Unsupported
from taxeroo.inputs import Schedule2, Schedule4
from taxeroo.prepare import prepare
from taxeroo.render import worksheet_html
from taxeroo.t2.rules import ruleset

ROOT = Path(__file__).resolve().parent.parent
PARAMETERS = load_all(ROOT / "data")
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
    "schedule8.classes": (),
    "schedule4": Schedule4((), None),
    "schedule2": Schedule2(Decimal(0), (), None),
}
#: code: (prefix, lower rate, higher rate, Schedule 5 line, name in the worksheet)
PROVINCES = {
    "BC": ("bc", "0.02", "0.12", "240", "British Columbia"),
    "MB": ("mb", "0", "0.12", "230", "Manitoba"),
    "NB": ("nb", "0.025", "0.14", "225", "New Brunswick"),
    "NL": ("nl", "0.02", "0.15", "200", "Newfoundland and Labrador"),
}


def engine(code: str, net_income: str, year: TaxYear = CALENDAR_2026) -> Engine:
    facts = {
        **BASE,
        "corporation.jurisdiction": code,
        "gifi.9999": Decimal(net_income),
    }
    return Engine(RULES, year, facts, PARAMETERS)


def amount(e: Engine, rule: str) -> Decimal:
    value = e.evaluate(rule)
    assert isinstance(value, Decimal), (rule, value)
    return value


@pytest.mark.parametrize("code", PROVINCES)
def test_parameters_are_the_cra_rates(code: str) -> None:
    _prefix, lower, higher, _, _ = PROVINCES[code]
    folder = f"ca-{code.lower()}"
    assert PARAMETERS[f"{folder}/higher_rate"].values[-1].value == Decimal(higher)
    assert PARAMETERS[f"{folder}/business_limit"].values[-1].value == Decimal(500000)
    rates = {v.effective: v.value for v in PARAMETERS[f"{folder}/lower_rate"].values}
    effective = max(d for d in rates if d <= CALENDAR_2026.end)
    assert rates[effective] == Decimal(lower)


@pytest.mark.parametrize("code", PROVINCES)
def test_income_within_the_business_limit(code: str) -> None:
    """77,440, all eligible for the SBD, at the lower rate."""
    prefix, lower, _, _, _ = PROVINCES[code]
    e = engine(code, "77440")
    assert amount(e, f"{prefix}.lower_rate_income") == Decimal(77440)
    assert amount(e, f"{prefix}.higher_rate_income") == Decimal(0)
    assert amount(e, "t2.line_760") == Decimal(77440) * Decimal(lower)


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("BC", "22000"),  # 2% × 500,000 + 12% × 100,000 = 10,000 + 12,000
        ("MB", "12000"),  # 0 + 12% × 100,000
        ("NB", "26500"),  # 12,500 + 14,000
        ("NL", "25000"),  # 10,000 + 15,000
    ],
)
def test_income_above_the_business_limit(code: str, expected: str) -> None:
    e = engine(code, "600000")
    assert amount(e, "t2.line_760") == Decimal(expected)


def test_newfoundland_and_labrador_rate_change_is_split_by_days() -> None:
    """July 1, 2025 to June 30, 2026: 184 days at 2.5% and 181 at 2%. On 100,000:
    100,000 × (2.5% × 184 + 2% × 181) / 365 = 2,252.05."""
    year = TaxYear(dt.date(2025, 7, 1), dt.date(2026, 6, 30))
    e = engine("NL", "100000", year)
    expected = Decimal(100000) * (Decimal("0.025") * 184 + Decimal("0.02") * 181) / 365
    assert abs(amount(e, "nl.tax_at_lower_rate") - expected) < Decimal("1e-18")
    assert round(amount(e, "t2.line_760"), 2) == Decimal("2252.05")


def test_newfoundland_and_labrador_scheduled_rates() -> None:
    """The CRA lists 1.5% from 2027 and 1% from 2028."""
    for start, rate in ((2027, "0.015"), (2028, "0.01")):
        year = TaxYear(dt.date(start, 1, 1), dt.date(start, 12, 31))
        assert amount(engine("NL", "100000", year), "t2.line_760") == 100000 * Decimal(rate)


@pytest.mark.parametrize("code", PROVINCES)
def test_only_the_return_jurisdiction_applies(code: str) -> None:
    e = engine(code, "77440")
    value = e.evaluate("nu.tax")
    assert isinstance(value, Unsupported)
    assert f"the jurisdiction is {code}" in value.reason


@pytest.mark.parametrize("code", PROVINCES)
def test_a_provincial_return_end_to_end(tmp_path: Path, code: str) -> None:
    """The nunavut-services example moved to each province: the federal figures don't change,
    and the provincial tax is the lower rate on 77,440."""
    _prefix, lower, _, line, name = PROVINCES[code]
    example = ROOT / "examples" / "nunavut-services"
    for file in ("return.toml", "trial-balance.csv"):
        shutil.copy(example / file, tmp_path / file)
    text = (tmp_path / "return.toml").read_text(encoding="utf-8")
    (tmp_path / "return.toml").write_text(
        text.replace('jurisdiction = "NU"', f'jurisdiction = "{code}"'), encoding="utf-8"
    )
    prepared = prepare(tmp_path / "return.toml", tmp_path / "trial-balance.csv")
    assert prepared.scope_problems == ()
    assert prepared.missing_inputs == ()
    values = {t.rule: t.value for t in prepared.trace}
    tax = Decimal(77440) * Decimal(lower)
    assert values["t2.line_700"] == Decimal("6969.60")
    assert values["t2.line_760"] == tax
    assert values["t2.balance"] == Decimal("6969.60") + tax - Decimal(6000)
    labels = [line.label for line in prepared.t2]
    assert f"Sch. 5, {line}" in labels
    assert "Sch. 5, 260" not in labels
    assert f"{name} tax before credits" in worksheet_html(prepared)
