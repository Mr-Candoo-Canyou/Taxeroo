# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for T5 dividend slips and the T5 Summary (taxeroo.t5). Fictional figures, worked by
hand from T4015(E) Rev. 26 (docs/research/t5.md)."""

from __future__ import annotations

import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.cli import main
from taxeroo.engine import NotApplicable, Unsupported
from taxeroo.inputs import InputError
from taxeroo.t5.prepare import (
    PreparedT5,
    due_date,
    next_weekday,
    prepare_t5,
    to_json,
    worksheet_html,
)

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "t5-dividends" / "t5.toml"
PAYER = """format_version = 1
[payer]
name = "Example Payer Ltd."
account = "000000000RZ0001"
year = {year}
"""


def write(tmp_path: Path, *slips: str, year: int = 2026) -> Path:
    """A t5.toml with the given [[slips]] bodies."""
    text = PAYER.format(year=year) + "".join(f"[[slips]]\n{s}\n" for s in slips)
    path = tmp_path / "t5.toml"
    path.write_text(text, encoding="utf-8")
    return path


def boxes(prepared: PreparedT5, number: int) -> dict[str, object]:
    return {line.label: line.entry.value for line in prepared.slips[number - 1].boxes}


def summary(prepared: PreparedT5) -> dict[str, object]:
    return {line.label: line.entry.value for line in prepared.summary}


def test_the_example() -> None:
    """Slip 1: 12,000 → box 11 13,800.00 → box 12 9.0301% = 1,246.1538 → 1,246.15.
    Slip 2: 333.33 → 383.3295 → 383.33 → 34.6150... → 34.62; 4,000 → 5,520.00 → 15.0198%
    = 829.09296 → 829.09. Slip 3 (a corporation): boxes 10 and 24 only. Slip 4: 40 → 46.00
    → 4.1538... → 4.15."""
    prepared = prepare_t5(EXAMPLE)
    assert prepared.scope_problems == ()
    assert boxes(prepared, 1) == {
        "10": Decimal("12000.00"),
        "11": Decimal("13800.00"),
        "12": Decimal("1246.15"),
        "24": Decimal("0"),
        "25": Decimal("0.00"),
        "26": Decimal("0.00"),
    }
    two = boxes(prepared, 2)
    assert [two[b] for b in ("10", "11", "12")] == [
        Decimal("333.33"),
        Decimal("383.33"),
        Decimal("34.62"),
    ]
    assert [two[b] for b in ("24", "25", "26")] == [
        Decimal("4000.00"),
        Decimal("5520.00"),
        Decimal("829.09"),
    ]
    three = boxes(prepared, 3)
    assert three["10"] == 0
    assert three["24"] == Decimal("25000.00")
    assert all(isinstance(three[b], NotApplicable) for b in ("11", "12", "25", "26"))
    assert summary(prepared) == {
        "10": Decimal("12373.33"),
        "11": Decimal("14229.33"),
        "12": Decimal("1284.92"),
        "24": Decimal("29000.00"),
        "25": Decimal("5520.00"),
        "26": Decimal("829.09"),
        "31": Decimal(4),
    }
    assert len(prepared.warnings) == 1
    assert "Slip 4" in prepared.warnings[0]
    assert "less than $50" in prepared.warnings[0]


def test_an_eligible_dividend_of_1000(tmp_path: Path) -> None:
    """1,000 × 1.38 = 1,380.00; × 15.0198% = 207.27324 → 207.27."""
    prepared = prepare_t5(
        write(tmp_path, 'recipient_type = 1\nname = "A"\neligible_dividends = 1000')
    )
    assert boxes(prepared, 1)["25"] == Decimal("1380.00")
    assert boxes(prepared, 1)["26"] == Decimal("207.27")


def test_computed_boxes_are_rounded_to_the_cent_and_inferred(tmp_path: Path) -> None:
    """0.01 × 1.15 = 0.0115 → 0.01, and the rounding is Taxeroo's, so the rule is inferred."""
    prepared = prepare_t5(write(tmp_path, 'recipient_type = 1\nname = "A"\nother_dividends = 0.01'))
    assert boxes(prepared, 1)["11"] == Decimal("0.01")
    basis = {line.label: line.entry.basis for line in prepared.slips[0].boxes}
    assert basis == {
        "10": "stated",
        "11": "inferred",
        "12": "inferred",
        "24": "stated",
        "25": "inferred",
        "26": "inferred",
    }


def test_a_government_gets_boxes_10_and_24_only(tmp_path: Path) -> None:
    prepared = prepare_t5(
        write(
            tmp_path,
            'recipient_type = 5\nname = "G"\nother_dividends = 100\neligible_dividends = 100',
        )
    )
    values = boxes(prepared, 1)
    assert values["10"] == values["24"] == Decimal(100)
    for box in ("11", "12", "25", "26"):
        value = values[box]
        assert isinstance(value, NotApplicable)
        assert "a government" in value.reason
    assert summary(prepared)["11"] == 0


def test_recipient_type_4_is_unsupported_for_the_gross_up_boxes(tmp_path: Path) -> None:
    prepared = prepare_t5(write(tmp_path, 'recipient_type = 4\nname = "T"\nother_dividends = 100'))
    values = boxes(prepared, 1)
    assert values["10"] == Decimal(100)
    assert isinstance(values["11"], Unsupported)
    assert isinstance(summary(prepared)["11"], Unsupported)
    assert summary(prepared)["10"] == Decimal(100)
    assert len(prepared.scope_problems) == 1
    assert "slip 1 (recipient type 4)" in prepared.scope_problems[0]


def test_years_before_2019_are_unsupported(tmp_path: Path) -> None:
    prepared = prepare_t5(
        write(tmp_path, 'recipient_type = 1\nname = "A"\nother_dividends = 100', year=2018)
    )
    assert isinstance(boxes(prepared, 1)["11"], Unsupported)
    assert any("before 2019" in p for p in prepared.scope_problems)


def test_more_than_5_slips_must_be_filed_by_internet(tmp_path: Path) -> None:
    slip = 'recipient_type = 1\nname = "A"\nother_dividends = 100'
    assert prepare_t5(write(tmp_path, *[slip] * 5)).warnings == ()
    prepared = prepare_t5(write(tmp_path, *[slip] * 6))
    assert summary(prepared)["31"] == 6
    assert len(prepared.warnings) == 1
    assert "by Internet" in prepared.warnings[0]


def test_the_50_dollar_test_counts_both_kinds_of_dividend(tmp_path: Path) -> None:
    under = 'recipient_type = 1\nname = "A"\nother_dividends = 24.99\neligible_dividends = 25'
    at = 'recipient_type = 1\nname = "B"\nother_dividends = 25\neligible_dividends = 25'
    prepared = prepare_t5(write(tmp_path, under, at))
    assert len(prepared.warnings) == 1
    assert prepared.warnings[0].startswith("Slip 1 (A): 49.99")


@pytest.mark.parametrize(
    ("year", "due", "on_time_by"),
    [
        (2026, dt.date(2027, 2, 28), dt.date(2027, 3, 1)),  # a Sunday
        (2027, dt.date(2028, 2, 29), dt.date(2028, 2, 29)),  # leap year, a Tuesday
        (2025, dt.date(2026, 2, 28), dt.date(2026, 3, 2)),  # a Saturday
    ],
)
def test_due_dates(year: int, due: dt.date, on_time_by: dt.date) -> None:
    assert due_date(year) == due
    assert next_weekday(due) == on_time_by


@pytest.mark.parametrize(
    ("slip", "problem"),
    [
        ('recipient_type = 6\nname = "A"\nother_dividends = 1', "recipient_type must be one of"),
        ('recipient_type = true\nname = "A"\nother_dividends = 1', "recipient_type must be one of"),
        ('recipient_type = 2\nname = "A"\nother_dividends = 1', "needs second_name"),
        (
            'recipient_type = 1\nname = "A"\nsecond_name = "B"\nother_dividends = 1',
            "second_name is only for a joint account",
        ),
        ('recipient_type = 1\nname = "A"', "enter other_dividends, eligible_dividends or both"),
        ('recipient_type = 1\nname = "A"\nother_dividends = 1.005', "at most two decimal places"),
        ('recipient_type = 1\nname = "A"\nother_dividends = -1', "zero or more"),
        ('recipient_type = 1\nname = ""\nother_dividends = 1', "name must be non-empty text"),
        ('recipient_type = 1\nname = "A"\ninterest = 1', "unknown key 'interest'"),
    ],
)
def test_slip_problems(tmp_path: Path, slip: str, problem: str) -> None:
    path = write(tmp_path, slip)
    with pytest.raises(InputError) as e:
        prepare_t5(path)
    assert any(problem in p and p.startswith("slip 1") for p in e.value.problems), e.value.problems


def test_file_problems(tmp_path: Path) -> None:
    path = tmp_path / "t5.toml"
    path.write_text(
        'format_version = 2\n[payer]\nname = "P"\naccount = "000000000RT0001"\nyear = 1999\n',
        encoding="utf-8",
    )
    with pytest.raises(InputError) as e:
        prepare_t5(path)
    problems = e.value.problems
    assert "format_version must be 1" in problems
    assert any("RZ program account" in p for p in problems)
    assert any("payer.year must be a calendar year" in p for p in problems)
    assert any("enter at least one slip" in p for p in problems)


def test_the_account_number_is_normalized(tmp_path: Path) -> None:
    path = write(tmp_path, 'recipient_type = 1\nname = "A"\nother_dividends = 1')
    path.write_text(
        path.read_text().replace("000000000RZ0001", "000000000 RZ 0001"), encoding="utf-8"
    )
    assert prepare_t5(path).ret.account == "000000000RZ0001"


def test_json_and_worksheet() -> None:
    prepared = prepare_t5(EXAMPLE)
    data = to_json(prepared)
    assert data["format"] == "taxeroo-t5/1"
    assert data["due"] == "2027-02-28"
    assert data["on_time_by"] == "2027-03-01"
    assert data["summary"]["12"] == {"rule": "t5.line_12", "state": "amount", "value": "1284.92"}
    assert data["slips"][2]["boxes"]["25"]["state"] == "not_applicable"
    assert data["slips"][1]["second_name"] == "Sample, Casey"
    json.dumps(data)
    html = worksheet_html(prepared, dt.date(2026, 12, 19))
    assert "Example Tundra Holdings Ltd." in html
    assert "Sample, Jordan and Sample, Casey" in html
    assert "1,284.92" in html
    assert "blank" in html
    assert "2027-03-01" in html
    assert "T4015 T5 Guide" in html


def test_the_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["t5", str(EXAMPLE.parent), "--out", str(tmp_path)]) == 0
    assert (tmp_path / "t5.html").exists()
    assert json.loads((tmp_path / "t5.json").read_text())["year"] == 2026
    out = capsys.readouterr().out
    assert "1,284.92" in out
    assert "  31  Total number of T5 slips filed" in out
    assert out.splitlines()[6].rstrip().endswith(" 4")


def test_the_command_reports_input_problems(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, 'recipient_type = 9\nname = "A"\nother_dividends = 1')
    assert main(["t5", str(tmp_path)]) == 1
    assert "recipient_type must be one of" in capsys.readouterr().err
