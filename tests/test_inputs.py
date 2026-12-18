# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for reading return.toml and trial-balance.csv (docs/input-format.md)."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.inputs import (
    InputError,
    ReturnFile,
    read_return,
    read_trial_balance,
    scope_problems,
)

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "nunavut-services"
RETURN = (EXAMPLE / "return.toml").read_text(encoding="utf-8")
TRIAL_BALANCE = (EXAMPLE / "trial-balance.csv").read_text(encoding="utf-8")


def write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def return_problems(tmp_path: Path, text: str) -> list[str]:
    with pytest.raises(InputError) as e:
        read_return(write(tmp_path, "return.toml", text))
    return e.value.problems


def tb_problems(tmp_path: Path, text: str) -> list[str]:
    with pytest.raises(InputError) as e:
        read_trial_balance(write(tmp_path, "trial-balance.csv", text))
    return e.value.problems


# --- return.toml -------------------------------------------------------------


def test_example_return() -> None:
    ret = read_return(EXAMPLE / "return.toml")
    assert ret.corporation.business_number == "000000000RC0001"
    assert ret.corporation.jurisdiction == "NU"
    assert ret.tax_year.start == dt.date(2026, 1, 1)
    assert ret.tax_year.days == 365
    assert ret.status.ccpc_throughout_year is True
    assert [s.common_shares_percent for s in ret.shareholders] == [60, 40]
    assert ret.shareholders[0].preferred_shares_percent == 0
    assert ret.adjustments[0].kind == "meals_and_entertainment"
    assert ret.adjustments[0].amount == Decimal("2400.00")
    assert ret.instalments == Decimal("6000.00")
    assert scope_problems(ret) == []


def test_business_number_may_have_spaces(tmp_path: Path) -> None:
    text = RETURN.replace('"000000000RC0001"', '"000000000 RC 0001"')
    assert read_return(write(tmp_path, "r.toml", text)).corporation.business_number == (
        "000000000RC0001"
    )


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('"000000000RC0001"', '"000000000RT0001"', "9 digits, then RC"),
        ('"000000000RC0001"', '"00000000RC0001"', "9 digits, then RC"),
        ('jurisdiction = "NU"', 'jurisdiction = "Nunavut"', "must be one of"),
        ("end = 2026-12-31", "end = 2025-12-31", "must not be before"),
        ("end = 2026-12-31", "end = 2027-01-07", "371 days"),
        ("end = 2026-12-31", 'end = "2026-12-31"', "must be a date"),
        ("first_return = false", 'first_return = "no"', "true or false"),
        ("first_return = false\n", "", "missing 'first_return'"),
        ("format_version = 1", "format_version = 2", "format_version must be 1"),
        ("instalments = 6000.00", "instalments = -1", "zero or more"),
        ("instalments = 6000.00", "instalments = 6000.001", "two decimal places"),
        ("amount = 2400.00", "amount = 0", "more than zero"),
        ('kind = "other_addition"', 'kind = "other_thing"', "must be one of"),
        ('note = "Golf club membership dues, account 6810"\n', "", "note must be non-empty"),
        ("common_shares_percent = 40", "common_shares_percent = 41", "101% of the common"),
        ("common_shares_percent = 40", "common_shares_percent = 140", "between 0 and 100"),
        ("common_shares_percent = 40", "", "give common_shares_percent"),
        ("[payments]", "[payment]", "unknown key 'payment'"),
        ('name = "Example Northern Services Ltd."', 'nmae = "X"', "unknown key 'nmae'"),
    ],
)
def test_invalid_return(tmp_path: Path, old: str, new: str, message: str) -> None:
    assert old in RETURN, f"test setup: {old!r}"
    problems = return_problems(tmp_path, RETURN.replace(old, new, 1))
    assert any(message in p for p in problems), problems


def test_every_problem_is_reported_at_once(tmp_path: Path) -> None:
    text = RETURN.replace('"NU"', '"XX"').replace("2026-12-31", "2025-01-01")
    problems = return_problems(tmp_path, text)
    assert len(problems) == 2, problems


def test_invalid_toml(tmp_path: Path) -> None:
    assert "not valid TOML" in return_problems(tmp_path, "format_version = \n")[0]


@pytest.mark.parametrize(
    ("old", "new", "reason"),
    [
        ('jurisdiction = "NU"', 'jurisdiction = "ON"', "only NU"),
        ("ccpc_throughout_year = true", "ccpc_throughout_year = false", "CCPC"),
        ("associated_or_related = false", "associated_or_related = true", "associated"),
        ("first_return = false", "first_return = true", "first return"),
        ("personal_services_business = false", "personal_services_business = true", "personal"),
        (
            "taxable_capital_over_10_million = false",
            "taxable_capital_over_10_million = true",
            "$10 million",
        ),
    ],
)
def test_scope(tmp_path: Path, old: str, new: str, reason: str) -> None:
    ret: ReturnFile = read_return(write(tmp_path, "r.toml", RETURN.replace(old, new)))
    problems = scope_problems(ret)
    assert len(problems) == 1, problems
    assert reason in problems[0], problems


# --- trial-balance.csv -------------------------------------------------------


def test_example_trial_balance() -> None:
    tb = read_trial_balance(EXAMPLE / "trial-balance.csv")
    assert sum(a.balance for a in tb.accounts) == 0
    by_gifi = tb.by_gifi()
    assert by_gifi["8000"] == Decimal("-250000.00")
    assert by_gifi["8523"] == Decimal("2400.00")
    # Exact cents are kept; rounding to dollars happens later.
    assert by_gifi["1002"] == Decimal("72090.80")


def test_accounts_with_the_same_gifi_code_are_added(tmp_path: Path) -> None:
    text = "account_number,account_name,gifi_code,balance\n1,A,1001,10.25\n2,B,1001,5.50\n"
    text += "3,C,3500,-15.75\n"
    assert read_trial_balance(write(tmp_path, "tb.csv", text)).by_gifi()["1001"] == Decimal("15.75")


def test_byte_order_mark_is_ignored(tmp_path: Path) -> None:
    path = tmp_path / "tb.csv"
    path.write_bytes(b"\xef\xbb\xbf" + TRIAL_BALANCE.encode("utf-8"))
    assert read_trial_balance(path).accounts


HEADER = "account_number,account_name,gifi_code,balance\n"


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ("1,Cash,1001,10.00\n2,Shares,3500,-9.00\n", "don't balance"),
        ("1,Cash,1001,10.001\n2,Shares,3500,-10.001\n", "two decimal places"),
        ("1,Cash,1001,ten\n", "not a number"),
        ("1,Cash,1999,0\n", "not a GIFI amount item"),
        ("1,Name,0001,0\n", "not a GIFI amount item"),
        ("1,Total assets,2599,0\n", "is a total that Taxeroo computes"),
        ("1,Net income,9999,0\n", "is a total that Taxeroo computes"),
        ("1,Cash,1001,0\n1,Bank,1002,0\n", "appears twice"),
        ("1,,1001,0\n", "account_name must be non-empty"),
        ("1,Cash,1001\n", "expected 4 columns"),
        ("1,Cash,1001,0,extra\n", "expected 4 columns"),
        ("", "no accounts"),
    ],
)
def test_invalid_trial_balance(tmp_path: Path, rows: str, message: str) -> None:
    problems = tb_problems(tmp_path, HEADER + rows)
    assert any(message in p for p in problems), problems


def test_wrong_header(tmp_path: Path) -> None:
    assert "first row must be" in tb_problems(tmp_path, "account,name,gifi,amount\n")[0]
