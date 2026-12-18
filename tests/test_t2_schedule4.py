# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for Schedule 4, Part 1 (non-capital losses) and T2 line 331."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.data_files import load_all
from taxeroo.engine import Engine, TaxYear, Unsupported
from taxeroo.inputs import InputError, LossBalance, Schedule4, read_return
from taxeroo.t2.rules import ruleset
from taxeroo.t2.schedule4 import by_year_of_origin, expired

D = Decimal
ROOT = Path(__file__).resolve().parent.parent
PARAMETERS = load_all(ROOT / "data")
CALENDAR_2026 = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 12, 31))
BASE: dict[str, object] = {
    "status.ccpc_throughout_year": True,
    "status.associated_or_related": False,
    "status.first_return": False,
    "status.personal_services_business": False,
    "status.taxable_capital_over_10_million": False,
    "corporation.jurisdiction": "NU",
    "schedule8.classes": (),
    "payments.instalments": D(0),
}
LOSSES = (
    LossBalance(dt.date(2020, 12, 31), D(10000)),
    LossBalance(dt.date(2023, 12, 31), D(30000)),
)


def engine(net_income: str, schedule4: Schedule4) -> Engine:
    facts = {**BASE, "gifi.9999": D(net_income), "schedule4": schedule4}
    return Engine(ruleset(), CALENDAR_2026, facts, PARAMETERS)


def lines(e: Engine, *names: str) -> list[object]:
    return [e.evaluate(n) for n in names]


def test_apply_the_maximum_oldest_first() -> None:
    """40,000 of losses against 25,000 of income: 25,000 applied (line 130 → 331), taxable
    income nil, 15,000 carried forward, all of it from 2023."""
    sch = Schedule4(LOSSES, None)
    e = engine("25000", sch)
    names = ("sch4.line_102", "sch4.line_110", "sch4.line_130", "t2.line_331", "t2.line_360")
    assert lines(e, *names, "sch4.line_180") == [
        D(40000), D(0), D(25000), D(25000), D(0), D(15000),
    ]  # fmt: skip
    rows = by_year_of_origin(sch, CALENDAR_2026, D(25000))
    assert [(r.applied, r.closing) for r in rows] == [(D(10000), D(0)), (D(15000), D(15000))]
    assert e.evaluate("t2.line_700") == D(0)


def test_apply_a_chosen_amount() -> None:
    e = engine("25000", Schedule4(LOSSES, D(5000)))
    assert lines(e, "t2.line_331", "t2.line_360", "sch4.line_180") == [
        D(5000), D(20000), D(35000),
    ]  # fmt: skip
    # Tax on the 20,000 left: 9% federal + 3% Nunavut, all eligible for the SBD.
    assert e.evaluate("t2.line_700") == D(1800)
    assert e.evaluate("t2.line_760") == D(600)


def test_cannot_apply_more_than_income_or_losses() -> None:
    value = engine("25000", Schedule4(LOSSES, D(30000))).evaluate("t2.line_331")
    assert isinstance(value, Unsupported)
    assert "more than can be applied" in value.reason
    assert isinstance(engine("25000", Schedule4((), D(1))).evaluate("t2.line_331"), Unsupported)


def test_a_loss_year_adds_to_the_balance_and_applies_nothing() -> None:
    e = engine("-19300", Schedule4(LOSSES, None))
    assert lines(e, "sch4.line_110", "sch4.line_130", "sch4.line_180", "t2.line_360") == [
        D(19300), D(0), D(59300), D(0),
    ]  # fmt: skip


@pytest.mark.parametrize(
    ("year_end", "is_expired"),
    [("2006-12-31", False), ("2005-12-31", True), ("2006-06-30", True), ("2025-12-31", False)],
)
def test_expiry_after_20_tax_years(year_end: str, is_expired: bool) -> None:
    """ "A non-capital loss expires after 20 tax years" (Schedule 4, note 1): a loss from the
    year ending 2006-12-31 can still be used in the year ending 2026-12-31."""
    assert expired(dt.date.fromisoformat(year_end), CALENDAR_2026) is is_expired


def test_expired_losses_go_on_line_100() -> None:
    old = (LossBalance(dt.date(2004, 12, 31), D(7000)), *LOSSES)
    e = engine("100000", Schedule4(old, None))
    assert lines(e, "sch4.amount_1m", "sch4.line_100", "sch4.line_102", "t2.line_331") == [
        D(47000), D(7000), D(40000), D(40000),
    ]  # fmt: skip


RETURN = (ROOT / "examples" / "nunavut-services" / "return.toml").read_text(encoding="utf-8")
SCH4 = (
    "[schedule4]                                # non-capital losses of previous years\n"
    'apply = "maximum"                          # none to carry forward\n'
)


@pytest.mark.parametrize(
    ("block", "message"),
    [
        ('[schedule4]\napply = "most"\n', "must be a number"),
        (
            '[schedule4]\napply = "maximum"\n[[schedule4.non_capital_losses]]\n'
            "year_end = 2026-06-30\nbalance = 100\n",
            "before this tax year starts",
        ),
        (
            '[schedule4]\napply = "maximum"\n[[schedule4.non_capital_losses]]\n'
            "year_end = 2025-12-31\nbalance = 100\n[[schedule4.non_capital_losses]]\n"
            "year_end = 2025-12-31\nbalance = 200\n",
            "appears twice",
        ),
        ("[schedule4]\n", "missing 'apply'"),
    ],
)
def test_schedule4_input_checks(tmp_path: Path, block: str, message: str) -> None:
    assert SCH4 in RETURN
    path = tmp_path / "return.toml"
    path.write_text(RETURN.replace(SCH4, block + "\n"), encoding="utf-8")
    with pytest.raises(InputError) as e:
        read_return(path)
    assert any(message in p for p in e.value.problems), e.value.problems
