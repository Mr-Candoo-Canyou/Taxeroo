# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for Schedule 4, Part 1 (non-capital losses) and T2 line 331."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.data_files import load_all
from taxeroo.engine import Engine, TaxYear, Unsupported
from taxeroo.inputs import InputError, LossBalance, Schedule2, Schedule4, read_return
from taxeroo.t2.rules import ruleset
from taxeroo.t2.schedule4 import YearRow, by_year_of_origin, expired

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
    "status.investment_income_over_50000_last_year": False,
    "status.specified_corporate_income": False,
    "corporation.jurisdiction": "NU",
    "schedule8.classes": (),
    "payments.instalments": D(0),
    "schedule2": Schedule2(D(0), (), None),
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


def test_carry_back_part_of_a_loss() -> None:
    """A 19,300 loss this year: 5,000 back to the first previous year and 4,300 to the third
    (lines 901 and 903). The rest, 10,000, joins the 40,000 brought forward on line 180."""
    sch = Schedule4(LOSSES, None, (D(5000), D(0), D(4300)))
    e = engine("-19300", sch)
    names = ("sch4.line_901", "sch4.line_902", "sch4.line_903", "sch4.amount_1r", "sch4.line_180")
    assert lines(e, "sch4.line_110", *names) == [
        D(19300), D(5000), D(0), D(4300), D(9300), D(50000),
    ]  # fmt: skip
    rows = by_year_of_origin(sch, CALENDAR_2026, D(0), D(19300), D(9300))
    assert rows[-1] == YearRow(CALENDAR_2026.end, D(19300), D(0), D(9300), D(10000))
    assert sum(r.closing for r in rows) == e.evaluate("sch4.line_180")


def test_no_carryback_by_default() -> None:
    e = engine("-19300", Schedule4((), None))
    assert lines(e, "sch4.amount_1r", "sch4.line_180") == [D(0), D(19300)]


def test_cannot_carry_back_more_than_this_years_loss() -> None:
    """Only the current-year loss goes back 3 years; a profitable year has nothing to carry
    back, and earlier losses can't be routed through the carryback lines."""
    for income, back in (("-1000", D("1000.01")), ("25000", D(1))):
        e = engine(income, Schedule4(LOSSES, None, (D(0), back, D(0))))
        value = e.evaluate("sch4.amount_1r")
        assert isinstance(value, Unsupported)
        assert "only the current-year loss" in value.reason
        assert isinstance(e.evaluate("sch4.line_180"), Unsupported)


def test_carryback_is_read_from_the_return(tmp_path: Path) -> None:
    path = tmp_path / "return.toml"
    block = (
        '[schedule4]\napply = "maximum"\n[schedule4.carryback]\n'
        "first_previous_year = 1200.50\nthird_previous_year = 300\n"
    )
    path.write_text(RETURN.replace(SCH4, block + "\n"), encoding="utf-8")
    sch = read_return(path).schedule4
    assert sch is not None
    assert sch.carryback == (D("1200.50"), D(0), D(300))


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
        (
            '[schedule4]\napply = "maximum"\n[schedule4.carryback]\nfourth_previous_year = 1\n',
            "unknown key 'fourth_previous_year'",
        ),
        (
            '[schedule4]\napply = "maximum"\n[schedule4.carryback]\nfirst_previous_year = -1\n',
            "must be zero or more",
        ),
    ],
)
def test_schedule4_input_checks(tmp_path: Path, block: str, message: str) -> None:
    assert SCH4 in RETURN
    path = tmp_path / "return.toml"
    path.write_text(RETURN.replace(SCH4, block + "\n"), encoding="utf-8")
    with pytest.raises(InputError) as e:
        read_return(path)
    assert any(message in p for p in e.value.problems), e.value.problems
