# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for Schedule 50 (shareholder information) and its input checks."""

from __future__ import annotations

from pathlib import Path

import pytest

from taxeroo.inputs import InputError, read_return
from taxeroo.t2 import schedule50

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "nunavut-services"
RETURN = (EXAMPLE / "return.toml").read_text(encoding="utf-8")
SHAREHOLDERS_START = RETURN.index("[[shareholders]]")
SHAREHOLDERS_END = RETURN.index("[[schedule1.adjustments]]")


def with_shareholders(tmp_path: Path, block: str) -> Path:
    path = tmp_path / "return.toml"
    path.write_text(
        RETURN[:SHAREHOLDERS_START] + block + "\n" + RETURN[SHAREHOLDERS_END:], encoding="utf-8"
    )
    return path


def test_example_schedule50() -> None:
    sch = schedule50.build(read_return(EXAMPLE / "return.toml"))
    assert [r.lines for r in sch.rows] == [
        {"100": "Shareholder A (fictional) (individual)", "400": "60", "500": ""},
        {"100": "Shareholder B (fictional) (corporation)", "200": "NR", "400": "40", "500": ""},
    ]
    assert sch.warnings == (
        "Shareholder A (fictional): no business, social insurance or trust number given "
        "(Schedule 50 asks for one)",
    )


def test_only_shareholders_with_10_percent_or_more(tmp_path: Path) -> None:
    block = """
[[shareholders]]
name = "Big holder (fictional)"
kind = "trust"
trust_number = "T00000000"
common_shares_percent = 90.5

[[shareholders]]
name = "Small holder (fictional)"
kind = "individual"
social_insurance_number = "000000000"
common_shares_percent = 9.5

[[shareholders]]
name = "Preferred holder (fictional)"
kind = "partnership"
business_number = "000000000RZ0001"
preferred_shares_percent = 10
"""
    sch = schedule50.build(read_return(with_shareholders(tmp_path, block)))
    assert [r.lines for r in sch.rows] == [
        {"100": "Big holder (fictional) (trust)", "350": "T00000000", "400": "90.5", "500": ""},
        {
            "100": "Preferred holder (fictional) (partnership)",
            "200": "000000000RZ0001",
            "400": "",
            "500": "10",
        },
    ]
    assert sch.warnings == ()


def test_no_large_shareholder_is_flagged(tmp_path: Path) -> None:
    sch = schedule50.build(read_return(with_shareholders(tmp_path, "")))
    assert sch.rows == ()
    assert "No shareholder holds 10% or more" in sch.warnings[0]


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ('kind = "person"', "kind must be one of"),
        ('kind = "individual"\nsocial_insurance_number = "12345678"', "doesn't match"),
        ('kind = "trust"\ntrust_number = "12345678"', "doesn't match"),
        ('kind = "corporation"\nbusiness_number = "123456789RC"', "doesn't match"),
        (
            'kind = "individual"\nbusiness_number = "NR"',
            "isn't used for a shareholder of kind 'individual'",
        ),
        (
            'kind = "individual"\nsocial_insurance_number = "000000000"\n'
            'trust_number = "T00000000"',
            "Provide only one number",
        ),
        ("", "missing 'kind'"),
    ],
)
def test_shareholder_input_checks(tmp_path: Path, fields: str, message: str) -> None:
    block = f'[[shareholders]]\nname = "X (fictional)"\n{fields}\ncommon_shares_percent = 50\n'
    with pytest.raises(InputError) as e:
        read_return(with_shareholders(tmp_path, block))
    assert any(message in p for p in e.value.problems), e.value.problems
