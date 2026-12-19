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
    "YT": ("yt", "0", "0.12", "245", "Yukon"),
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
        ("YT", "12000"),  # 0 + 12% × 100,000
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


#: Provinces whose business limit is above the federal one: code: (prefix, lower, higher,
#: limit for calendar 2026, Schedule 5 line, name).
OWN_LIMIT = {
    "PE": ("pe", "0.01", "0.15", "600000", "210", "Prince Edward Island"),
    "NS": ("ns", "0.015", "0.14", "700000", "215", "Nova Scotia"),
    "SK": ("sk", "0.01", "0.12", "600000", "235", "Saskatchewan"),
}


@pytest.mark.parametrize("code", OWN_LIMIT)
def test_the_lower_rate_reaches_the_provincial_limit(code: str) -> None:
    """Income of 900,000: the federal SBD stops at 500,000, but the lower rate applies up to
    the province's own limit, and the higher rate to the rest."""
    prefix, lower, higher, limit, _, _ = OWN_LIMIT[code]
    e = engine(code, "900000")
    assert amount(e, "t2.sbd_base") == Decimal(500000)
    assert amount(e, f"{prefix}.business_limit") == Decimal(limit)
    assert amount(e, f"{prefix}.lower_rate_income") == Decimal(limit)
    expected = Decimal(limit) * Decimal(lower) + (900000 - Decimal(limit)) * Decimal(higher)
    assert amount(e, "t2.line_760") == expected


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("PE", "774.40"),  # 1% of 77,440
        ("NS", "1161.60"),  # 1.5% of 77,440
        ("SK", "774.40"),  # 1% of 77,440
    ],
)
def test_own_limit_provinces_within_the_limit(code: str, expected: str) -> None:
    assert amount(engine(code, "77440"), "t2.line_760") == Decimal(expected)


def test_prince_edward_island_limit_and_rate_change_mid_year() -> None:
    """April 1, 2025 to March 31, 2026: 91 days before July 1, 2025 and 274 after. Limit
    500,000 × 91/365 + 600,000 × 274/365 = 575,068.49; higher rate 16% then 15%. Income
    700,000: 1% × 575,068.49 + (16% × 91 + 15% × 274)/365 × 124,931.51."""
    year = TaxYear(dt.date(2025, 4, 1), dt.date(2026, 3, 31))
    e = engine("PE", "700000", year)
    limit = (Decimal(500000) * 91 + Decimal(600000) * 274) / 365
    assert abs(amount(e, "pe.business_limit") - limit) < Decimal("1e-18")
    higher = (Decimal("0.16") * 91 + Decimal("0.15") * 274) / 365
    expected = limit * Decimal("0.01") + (700000 - limit) * higher
    assert abs(amount(e, "t2.line_760") - expected) < Decimal("1e-18")
    assert round(limit, 2) == Decimal("575068.49")


def test_a_short_year_prorates_the_provincial_limit() -> None:
    """July 1 to December 31, 2026 (184 days): Saskatchewan's limit is 600,000 × 184/365."""
    year = TaxYear(dt.date(2026, 7, 1), dt.date(2026, 12, 31))
    e = engine("SK", "400000", year)
    limit = Decimal(600000) * 184 / 365
    assert abs(amount(e, "sk.lower_rate_income") - limit) < Decimal("1e-18")


def test_interest_stays_at_the_higher_rate() -> None:
    """Line 400 excludes interest, so it is taxed at the higher rate even under the limit."""
    facts = {
        **BASE,
        "corporation.jurisdiction": "SK",
        "gifi.9999": Decimal(87440),
        "gifi.8094": Decimal(10000),
        "schedule7.related_expenses": Decimal(0),
    }
    e = Engine(RULES, CALENDAR_2026, facts, PARAMETERS)
    assert amount(e, "sk.lower_rate_income") == Decimal(77440)
    assert amount(e, "t2.line_760") == Decimal("774.40") + Decimal("1200.00")


@pytest.mark.parametrize("code", OWN_LIMIT)
def test_an_own_limit_return_end_to_end(tmp_path: Path, code: str) -> None:
    _, lower, _, _, line, name = OWN_LIMIT[code]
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
    assert values["t2.line_760"] == Decimal(77440) * Decimal(lower)
    labels = [line.label for line in prepared.t2]
    assert f"Sch. 5, {line}" in labels
    assert f"{name} business limit for the year" in worksheet_html(prepared)
