# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for Northwest Territories tax (2% and 11.5%) and T2 line 760 for a corporation
whose only permanent establishment is there. Fictional figures, worked by hand."""

from __future__ import annotations

import datetime as dt
import shutil
from decimal import Decimal
from pathlib import Path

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
    "corporation.jurisdiction": "NT",
    "schedule8.classes": (),
    "schedule4": Schedule4((), None),
    "schedule2": Schedule2(Decimal(0), (), None),
}


def engine(net_income: str) -> Engine:
    return Engine(RULES, CALENDAR_2026, {**BASE, "gifi.9999": Decimal(net_income)}, PARAMETERS)


def test_parameters_are_the_cra_rates() -> None:
    assert PARAMETERS["ca-nt/lower_rate"].values[-1].value == Decimal("0.02")
    assert PARAMETERS["ca-nt/higher_rate"].values[-1].value == Decimal("0.115")
    assert PARAMETERS["ca-nt/business_limit"].values[-1].value == Decimal(500000)


def test_income_within_the_business_limit() -> None:
    """77,440, all eligible for the SBD: 2% = 1,548.80."""
    e = engine("77440")
    assert e.evaluate("nt.lower_rate_income") == Decimal(77440)
    assert e.evaluate("nt.higher_rate_income") == Decimal(0)
    assert e.evaluate("t2.line_760") == Decimal("1548.80")


def test_income_above_the_business_limit() -> None:
    """600,000: 2% of 500,000 + 11.5% of 100,000 = 10,000 + 11,500 = 21,500."""
    e = engine("600000")
    assert e.evaluate("nt.tax_at_lower_rate") == Decimal(10000)
    assert e.evaluate("nt.tax_at_higher_rate") == Decimal(11500)
    assert e.evaluate("nt.tax") == Decimal(21500)
    assert e.evaluate("t2.line_760") == Decimal(21500)


def test_the_other_territory_does_not_apply() -> None:
    value = engine("77440").evaluate("nu.tax")
    assert isinstance(value, Unsupported)
    assert "the jurisdiction is NT" in value.reason


def test_a_northwest_territories_return_end_to_end(tmp_path: Path) -> None:
    """The nunavut-services example moved to the Northwest Territories: the federal figures
    don't change, the territorial tax is 2% of 77,440 = 1,548.80, and the balance owing is
    6,969.60 + 1,548.80 − 6,000 of instalments = 2,518.40."""
    example = ROOT / "examples" / "nunavut-services"
    for name in ("return.toml", "trial-balance.csv"):
        shutil.copy(example / name, tmp_path / name)
    text = (tmp_path / "return.toml").read_text(encoding="utf-8")
    (tmp_path / "return.toml").write_text(
        text.replace('jurisdiction = "NU"', 'jurisdiction = "NT"'), encoding="utf-8"
    )
    prepared = prepare(tmp_path / "return.toml", tmp_path / "trial-balance.csv")
    assert prepared.scope_problems == ()
    values = {t.rule: t.value for t in prepared.trace}
    assert values["t2.line_700"] == Decimal("6969.60")
    assert values["t2.line_760"] == Decimal("1548.80")
    assert values["t2.balance"] == Decimal("2518.40")
    labels = [line.label for line in prepared.t2]
    assert "Sch. 5, 250" in labels
    assert "Sch. 5, 260" not in labels
    assert "Northwest Territories tax before credits" in worksheet_html(prepared)
