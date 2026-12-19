# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for Schedule 2, Parts 1 and 2 (charitable donations), line 311 and Schedule 1 line
112. Fictional figures, worked by hand from the form's lines (see src/taxeroo/t2/schedule2.py)."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.data_files import load_all
from taxeroo.engine import Engine, MissingInput, TaxYear, Unsupported
from taxeroo.inputs import (
    DonationBalance,
    InputError,
    LossBalance,
    Schedule2,
    Schedule4,
    read_return,
)
from taxeroo.t2.rules import ruleset
from taxeroo.t2.schedule2 import by_year_of_origin
from taxeroo.t2.schedule4 import YearRow, expired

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
}
NO_LOSSES = Schedule4((), None)
BROUGHT_FORWARD = (
    DonationBalance(dt.date(2020, 12, 31), D(500)),  # more than 5 tax years ago: expired
    DonationBalance(dt.date(2022, 12, 31), D(1000)),
)


def engine(
    net_income: str,
    schedule2: Schedule2 | None,
    donations_in_books: str = "0",
    schedule4: Schedule4 = NO_LOSSES,
) -> Engine:
    facts = {**BASE, "gifi.9999": D(net_income), "schedule4": schedule4}
    if donations_in_books != "0":
        facts["gifi.8522"] = D(donations_in_books)
    if schedule2 is not None:
        facts["schedule2"] = schedule2
    return Engine(ruleset(), CALENDAR_2026, facts, PARAMETERS)


def lines(e: Engine, *names: str) -> list[object]:
    return [e.evaluate(n) for n in names]


def test_donations_added_back_then_deducted() -> None:
    """Books show 37,000 after 3,000 of donations (GIFI 8522). Schedule 1 adds the 3,000 back
    (line 112), so net income for tax purposes is 40,000. Available: 1,000 from 2022 (the 500
    from 2020 expired) plus 3,000 made this year; the limit is 75% of 40,000 = 30,000, so all
    4,000 are deducted on line 311 and taxable income is 36,000."""
    sch = Schedule2(D(3000), BROUGHT_FORWARD, None)
    e = engine("37000", sch, donations_in_books="3000")
    assert lines(e, "sch1.line_112", "t2.line_300") == [D(3000), D(40000)]
    names = ("sch2.amount_1a", "sch2.line_239", "sch2.line_240", "sch2.line_210")
    assert lines(e, *names) == [D(1500), D(500), D(1000), D(3000)]
    names = ("sch2.amount_1d", "sch2.amount_2a", "sch2.amount_2h", "sch2.line_260")
    assert lines(e, *names) == [D(4000), D(30000), D(4000), D(4000)]
    assert lines(e, "sch2.line_280", "t2.line_311", "t2.line_360") == [D(0), D(4000), D(36000)]
    # 9% federal and 3% Nunavut on 36,000, all eligible for the small business deduction.
    assert lines(e, "t2.line_700", "t2.line_760") == [D(3240), D(1080)]
    rows = by_year_of_origin(sch, CALENDAR_2026, D(4000))
    assert rows == (
        YearRow(dt.date(2020, 12, 31), D(500), D(500), D(0), D(0)),
        YearRow(dt.date(2022, 12, 31), D(1000), D(0), D(1000), D(0)),
        YearRow(CALENDAR_2026.end, D(3000), D(0), D(3000), D(0)),
    )


def test_the_75_percent_limit() -> None:
    """20,000 brought forward against 10,000 of net income: 7,500 deducted, 12,500 left."""
    sch = Schedule2(D(0), (DonationBalance(dt.date(2024, 12, 31), D(20000)),), None)
    e = engine("10000", sch)
    names = ("sch2.amount_2a", "sch2.amount_2h", "t2.line_311", "sch2.line_280", "t2.line_360")
    assert lines(e, *names) == [D(7500), D(7500), D(7500), D(12500), D(2500)]


def test_no_deduction_in_a_loss_year() -> None:
    """ "you cannot claim donations to create or increase a loss": the 1,000 made this year is
    added back, the net loss of 5,000 stays, and the 1,000 is carried forward."""
    e = engine("-6000", Schedule2(D(1000), (), None), donations_in_books="1000")
    names = ("t2.line_300", "sch2.amount_2h", "t2.line_311", "sch2.line_280", "sch4.line_110")
    assert lines(e, *names) == [D(-5000), D(0), D(0), D(1000), D(5000)]


def test_apply_a_chosen_amount_first_in_first_out() -> None:
    sch = Schedule2(D(3000), BROUGHT_FORWARD, D(1500))
    e = engine("37000", sch, donations_in_books="3000")
    assert lines(e, "t2.line_311", "sch2.line_280", "t2.line_360") == [
        D(1500), D(2500), D(38500),
    ]  # fmt: skip
    rows = by_year_of_origin(sch, CALENDAR_2026, D(1500))
    assert [(r.applied, r.closing) for r in rows] == [
        (D(0), D(0)), (D(1000), D(0)), (D(500), D(2500)),
    ]  # fmt: skip


def test_cannot_apply_more_than_the_maximum() -> None:
    value = engine("10000", Schedule2(D(0), BROUGHT_FORWARD, D(1001))).evaluate("t2.line_311")
    assert isinstance(value, Unsupported)
    assert "more than amount 2H" in value.reason


def test_donations_in_the_books_need_schedule2() -> None:
    e = engine("37000", None, donations_in_books="3000")
    for name in ("sch1.line_112", "t2.line_300"):
        value = e.evaluate(name)
        assert isinstance(value, MissingInput)
        assert value.inputs == ("schedule2",)


def test_line_311_needs_an_answer_even_without_donations_in_the_books() -> None:
    """Donations brought forward aren't in the books, so line 311 waits for [schedule2]."""
    e = engine("10000", None)
    assert e.evaluate("sch1.line_112") == D(0)
    assert e.evaluate("t2.line_300") == D(10000)
    assert isinstance(e.evaluate("t2.line_311"), MissingInput)


def test_donations_are_claimed_before_losses() -> None:
    """With both at "maximum", donations (5 years) go first, then losses (20 years) take the
    rest of net income: 40,000 − 4,000 = 36,000 of the 50,000 losses."""
    losses = Schedule4((LossBalance(dt.date(2024, 12, 31), D(50000)),), None)
    sch = Schedule2(D(3000), BROUGHT_FORWARD, None)
    e = engine("37000", sch, donations_in_books="3000", schedule4=losses)
    assert lines(e, "t2.line_311", "t2.line_331", "t2.line_360", "sch4.line_180") == [
        D(4000), D(36000), D(0), D(14000),
    ]  # fmt: skip


@pytest.mark.parametrize(
    ("year_end", "is_expired"),
    [("2021-12-31", False), ("2020-12-31", True), ("2021-06-30", True)],
)
def test_expiry_after_five_tax_years(year_end: str, is_expired: bool) -> None:
    """Gifts can be claimed "in any of the five following tax years": gifts from the year
    ending 2021-12-31 can still be claimed in the year ending 2026-12-31."""
    assert expired(dt.date.fromisoformat(year_end), CALENDAR_2026, 5) is is_expired


RETURN = (ROOT / "examples" / "nunavut-services" / "return.toml").read_text(encoding="utf-8")
SCH2 = (
    "[schedule2]                                # charitable donations\n"
    "donations_made = 0.00                      # none this year or brought forward\n"
    'apply = "maximum"\n'
)


def test_schedule2_is_read_from_the_return(tmp_path: Path) -> None:
    block = (
        "[schedule2]\ndonations_made = 250.00\napply = 100\n[[schedule2.carried_forward]]\n"
        "year_end = 2024-12-31\nbalance = 75.50\n"
    )
    path = tmp_path / "return.toml"
    assert SCH2 in RETURN
    path.write_text(RETURN.replace(SCH2, block), encoding="utf-8")
    sch = read_return(path).schedule2
    assert sch == Schedule2(
        D("250.00"), (DonationBalance(dt.date(2024, 12, 31), D("75.50")),), D(100)
    )


@pytest.mark.parametrize(
    ("block", "message"),
    [
        ('[schedule2]\napply = "maximum"\n', "missing 'donations_made'"),
        ("[schedule2]\ndonations_made = 0\n", "missing 'apply'"),
        ('[schedule2]\ndonations_made = -1\napply = "maximum"\n', "must be zero or more"),
        (
            '[schedule2]\ndonations_made = 0\napply = "maximum"\n[[schedule2.carried_forward]]\n'
            "year_end = 2026-03-31\nbalance = 100\n",
            "before this tax year starts",
        ),
        (
            '[schedule2]\ndonations_made = 0\napply = "maximum"\ncultural_gifts = 5\n',
            "unknown key 'cultural_gifts'",
        ),
    ],
)
def test_schedule2_input_checks(tmp_path: Path, block: str, message: str) -> None:
    assert SCH2 in RETURN
    path = tmp_path / "return.toml"
    path.write_text(RETURN.replace(SCH2, block), encoding="utf-8")
    with pytest.raises(InputError) as e:
        read_return(path)
    assert any(message in p for p in e.value.problems), e.value.problems
