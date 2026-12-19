# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for a first return after incorporation: Schedule 101 (the opening balance sheet)
and the checks that a new corporation brings nothing forward from an earlier year."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from taxeroo.inputs import InputError, read_return
from taxeroo.prepare import OPENING_BALANCES, prepare
from taxeroo.render import to_json, worksheet_html

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "first-year"


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    for name in ("return.toml", "trial-balance.csv", "opening-balances.csv"):
        shutil.copy(EXAMPLE / name, tmp_path / name)
    return tmp_path


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def test_schedule101_is_built_and_shown(folder: Path) -> None:
    prepared = prepare(
        folder / "return.toml",
        folder / "trial-balance.csv",
        opening_balances_file=folder / "opening-balances.csv",
    )
    assert prepared.scope_problems == ()
    assert prepared.schedule101 is not None
    assert prepared.schedule101.schedule("100")["2599"] == 100
    data = to_json(prepared)
    assert data["gifi_opening"]["amounts"]["3620"] == 100
    html = worksheet_html(prepared)
    assert "Schedule 101 (opening balance sheet)" in html
    assert "Schedule 24" in html


def test_a_first_return_without_opening_balances_is_missing_input(folder: Path) -> None:
    prepared = prepare(folder / "return.toml", folder / "trial-balance.csv")
    assert prepared.schedule101 is None
    assert OPENING_BALANCES in prepared.missing_inputs
    assert "Missing: add <code>opening-balances.csv</code>" in worksheet_html(prepared)


def test_opening_balances_only_for_a_first_return(folder: Path) -> None:
    edit(folder / "return.toml", "first_return = true", "first_return = false")
    with pytest.raises(InputError) as e:
        prepare(
            folder / "return.toml",
            folder / "trial-balance.csv",
            opening_balances_file=folder / "opening-balances.csv",
        )
    assert "only for a first return" in e.value.problems[0]


def test_opening_balances_have_no_income_or_expenses(folder: Path) -> None:
    (folder / "opening-balances.csv").write_text(
        "account_number,account_name,gifi_code,balance\n"
        "1000,Bank,1002,100.00\n4000,Revenue,8000,-100.00\n",
        encoding="utf-8",
    )
    with pytest.raises(InputError) as e:
        prepare(
            folder / "return.toml",
            folder / "trial-balance.csv",
            opening_balances_file=folder / "opening-balances.csv",
        )
    assert "8000" in e.value.problems[0]
    assert "not a balance sheet item" in e.value.problems[0]


def test_retained_earnings_should_carry_over(folder: Path) -> None:
    """Schedule 101's retained earnings should be where Schedule 100's year starts (3660)."""
    (folder / "opening-balances.csv").write_text(
        "account_number,account_name,gifi_code,balance\n"
        "1000,Bank,1002,600.00\n3000,Common shares,3500,-100.00\n"
        "3100,Retained earnings,3660,-500.00\n",
        encoding="utf-8",
    )
    prepared = prepare(
        folder / "return.toml",
        folder / "trial-balance.csv",
        opening_balances_file=folder / "opening-balances.csv",
    )
    assert any("3849" in f and "3660" in f for f in prepared.schedule101_findings)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("opening_ucc = 0.00", "opening_ucc = 500.00", "schedule8 class 8: opening_ucc must be 0"),
        (
            'apply = "maximum"                          # none: this is the first year',
            'apply = "maximum"\n[[schedule4.non_capital_losses]]\n'
            "year_end = 2025-12-31\nbalance = 100\n",
            "schedule4.non_capital_losses: a first return",
        ),
        (
            'donations_made = 0.00                      # none\napply = "maximum"',
            'donations_made = 0.00\napply = "maximum"\n[[schedule2.carried_forward]]\n'
            "year_end = 2025-12-31\nbalance = 100\n",
            "schedule2.carried_forward: a first return",
        ),
    ],
)
def test_nothing_comes_from_an_earlier_year(folder: Path, old: str, new: str, message: str) -> None:
    edit(folder / "return.toml", old, new)
    with pytest.raises(InputError) as e:
        read_return(folder / "return.toml")
    assert any(message in p for p in e.value.problems), e.value.problems
