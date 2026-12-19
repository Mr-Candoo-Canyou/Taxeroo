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
        ('kind = "club_dues"', 'kind = "other_thing"', "must be one of"),
        (
            'kind = "club_dues"                         # Schedule 1 line 120\namount = 350.00\n'
            'note = "Golf club membership dues, account 6810"',
            'kind = "other_addition"\namount = 350.00',
            "note must be non-empty",
        ),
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
        (
            'jurisdiction = "NU"',
            'jurisdiction = "QC"',
            "only BC, MB, NB, NL, NS, NT, NU, ON, PE, SK, YT",
        ),
        ("ccpc_throughout_year = true", "ccpc_throughout_year = false", "CCPC"),
        ("associated_or_related = false", "associated_or_related = true", "associated"),
        ("personal_services_business = false", "personal_services_business = true", "personal"),
        (
            "taxable_capital_over_10_million = false",
            "taxable_capital_over_10_million = true",
            "$10 million",
        ),
        (
            "investment_income_over_50000_last_year = false",
            "investment_income_over_50000_last_year = true",
            "passive income",
        ),
        ("specified_corporate_income = false", "specified_corporate_income = true", "specified"),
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


# --- Schedule 141 --------------------------------------------------------------


def test_schedule141_matches_rc4088_example_3() -> None:
    """The example return answers as RC4088's Appendix D, Example 3 does: 111, 095 yes,
    097 no; 302 (compilation); no 099; 101 and 107 yes, the other Part 4 lines no; 310."""
    sch = read_return(EXAMPLE / "return.toml").schedule141
    assert sch is not None
    assert sch.lines() == {
        "095": True,
        "097": False,
        "101": True,
        "104": False,
        "105": False,
        "106": False,
        "107": True,
        "108": False,
        "111": True,
        "200": False,
        "250": False,
        "255": False,
        "260": False,
        "265": False,
        "302": True,
        "310": True,
    }


def test_schedule141_is_optional_until_answered(tmp_path: Path) -> None:
    start = RETURN.index("[schedule141]")
    text = RETURN[:start] + RETURN[RETURN.index("[payments]") :]
    assert read_return(write(tmp_path, "r.toml", text)).schedule141 is None


SCH141_AUDIT = RETURN.replace(
    'involvement = ["compilation_engagement"]', 'involvement = ["auditor_report"]'
)


@pytest.mark.parametrize(
    ("text", "old", "new", "message"),
    [
        (RETURN, "has_accounting_designation = true", "", "required when person_identified"),
        (
            RETURN,
            "person_identified = true",
            "person_identified = false",
            "leave it out when person_identified is false",
        ),
        (RETURN, '["compilation_engagement"]', "[]", "Choose one or more"),
        (RETURN, '["compilation_engagement"]', '["tax_advice"]', "is not one of"),
        (RETURN, '["compilation_engagement"]', '["other"]', "involvement_other must be"),
        (RETURN, "commitments = true", 'commitments = "yes"', "true or false"),
        (RETURN, "commitments = true", "", "missing 'commitments'"),
        (SCH141_AUDIT, "notes_prepared", "reservation = true\nnotes_prepared", ""),
        (SCH141_AUDIT, "", "", "line 099) is required"),
        (
            RETURN,
            "notes_prepared",
            "reservation = false\nnotes_prepared",
            "applies only to an audit",
        ),
        (
            RETURN,
            '["prepared_return_and_financial_information"]',
            '["prepared_return_and_financial_information", '
            '"prepared_return_and_financial_information"]',
            "twice",
        ),
    ],
)
def test_schedule141_validation(
    tmp_path: Path, text: str, old: str, new: str, message: str
) -> None:
    assert old in text, f"test setup: {old!r}"
    changed = text.replace(old, new, 1) if old else text
    path = write(tmp_path, "r.toml", changed)
    if not message:
        sch = read_return(path).schedule141
        assert sch is not None
        assert sch.lines()["099"] is True
        assert sch.lines()["300"] is True
        return
    with pytest.raises(InputError) as e:
        read_return(path)
    assert any(message in p for p in e.value.problems), e.value.problems


def test_schedule141_line_200_is_out_of_scope(tmp_path: Path) -> None:
    text = RETURN.replace(
        "impairment_or_fair_value_changes = false", "impairment_or_fair_value_changes = true"
    )
    problems = scope_problems(read_return(write(tmp_path, "r.toml", text)))
    assert problems == [
        "Schedule 141 line 200 is yes: the amounts on lines 210 to 236 are not supported yet"
    ]
