# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for Schedule 1 (net income for tax purposes, line 300) and line 400."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo import gifi_statements
from taxeroo.engine import Engine, MissingInput, Unsupported
from taxeroo.inputs import Account, ReturnFile, TrialBalance, read_return, read_trial_balance
from taxeroo.t2.facts import build_facts
from taxeroo.t2.rules import ruleset

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "nunavut-services"
# Schedule 8 isn't built yet; these stand in for its results (fictional figures).
SCHEDULE8 = {
    "schedule8.cca": Decimal(7200),
    "schedule8.recapture": Decimal(0),
    "schedule8.terminal_loss": Decimal(0),
}


@pytest.fixture(scope="module")
def ret() -> ReturnFile:
    return read_return(EXAMPLE / "return.toml")


def make_engine(
    ret: ReturnFile,
    tb: TrialBalance | None = None,
    extra: dict[str, object] | None = None,
) -> Engine:
    tb = tb or read_trial_balance(EXAMPLE / "trial-balance.csv")
    statements = gifi_statements.build(tb)
    facts = build_facts(ret, statements, SCHEDULE8 if extra is None else extra)
    return Engine(ruleset(), ret.tax_year, facts, {})


def test_example_worked_by_hand(ret: ReturnFile) -> None:
    """Net income 67,590 (GIFI 9999) + income taxes 9,500 + amortization 6,000 + half of
    2,400 meals (1,200) + club dues 350 (other additions) - CCA 7,200 = 77,440."""
    e = make_engine(ret)
    expected = {
        "sch1.amount_a": 67590,
        "sch1.line_101": 9500,
        "sch1.line_102": 0,
        "sch1.line_104": 6000,
        "sch1.line_106": 0,
        "sch1.line_107": 0,
        "sch1.line_121": 1200,
        "sch1.line_199": 350,
        "sch1.line_500": 17050,
        "sch1.amount_b": 84640,
        "sch1.line_403": 7200,
        "sch1.line_404": 0,
        "sch1.line_499": 0,
        "sch1.line_510": 7200,
        "sch1.amount_c": 77440,
        "t2.line_300": 77440,
        "t2.line_400": 77440,
    }
    assert {name: e.evaluate(name) for name in expected} == {
        k: Decimal(v) for k, v in expected.items()
    }


def test_trace_marks_inferred_rules(ret: ReturnFile) -> None:
    e = make_engine(ret)
    e.evaluate("t2.line_400")
    entries = {t.rule: t for t in e.trace()}
    assert entries["sch1.line_101"].basis == "inferred"
    assert entries["sch1.line_121"].basis == "stated"
    assert entries["t2.line_400"].basis == "inferred"
    assert "line 9999 of Schedule 125" in entries["sch1.amount_a"].sources[0].quote


def test_missing_schedule8_results_are_all_reported(ret: ReturnFile) -> None:
    e = make_engine(ret, extra={})
    assert e.evaluate("t2.line_300") == MissingInput(
        ("schedule8.recapture", "schedule8.cca", "schedule8.terminal_loss")
    )


def test_meals_in_the_books_without_an_adjustment_is_missing_input(tmp_path: Path) -> None:
    text = (EXAMPLE / "return.toml").read_text(encoding="utf-8")
    start = text.index("[[schedule1.adjustments]]")
    end = text.index("[[schedule1.adjustments]]", start + 1)
    path = tmp_path / "return.toml"
    path.write_text(text[:start] + text[end:], encoding="utf-8")
    ret_no_meals = read_return(path)
    e = make_engine(ret_no_meals)
    assert e.evaluate("sch1.line_121") == MissingInput(("schedule1.meals_and_entertainment",))


def tb(*rows: tuple[str, str]) -> TrialBalance:
    return TrialBalance(
        tuple(Account(str(i), f"Account {i}", c, Decimal(b)) for i, (c, b) in enumerate(rows))
    )


def test_investment_income_is_unsupported_for_line_400(ret: ReturnFile) -> None:
    books = tb(("1001", "1000"), ("8094", "-100"), ("8000", "-900"))
    e = make_engine(ret, books)
    value = e.evaluate("t2.line_400")
    assert isinstance(value, Unsupported)
    assert "8094" in value.reason


def test_a_loss_gives_nil_active_business_income(ret: ReturnFile) -> None:
    books = tb(("1001", "-500"), ("8000", "-1000"), ("9060", "1500"))
    e = make_engine(ret, books)
    # Loss of 500, plus the example's meals (1,200) and club dues (350), minus CCA 7,200.
    assert e.evaluate("t2.line_300") == Decimal(-6150)
    assert e.evaluate("t2.line_400") == Decimal(0)
