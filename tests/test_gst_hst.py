# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the GST/HST return, regular method (taxeroo.gst). Fictional figures, worked by
hand from the CRA's line instructions (docs/research/gst-hst.md, section 1)."""

from __future__ import annotations

import shutil
import tomllib
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.cli import main
from taxeroo.gst.prepare import PreparedGst, prepare_gst, to_json, worksheet_html
from taxeroo.inputs import InputError

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "gst-hst-ontario" / "gst-hst.toml"


def write(tmp_path: Path, **changes: dict[str, object]) -> Path:
    """The example with some values changed, section by section."""
    with EXAMPLE.open("rb") as f:
        data = tomllib.load(f)
    for section, values in changes.items():
        data[section] = {**data[section], **values}
    lines = ["format_version = 1"]
    for section in ("registrant", "period", "revenue", "tax"):
        lines.append(f"[{section}]")
        for key, value in data[section].items():
            dated = key in {"start", "end"}
            shown = f'"{value}"' if isinstance(value, str) and not dated else str(value)
            lines.append(f"{key} = {shown}")
    path = tmp_path / "gst-hst.toml"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def values(prepared: PreparedGst) -> dict[str, Decimal]:
    out = {}
    for line in prepared.lines:
        assert isinstance(line.entry.value, Decimal), (line.label, line.entry.value)
        out[line.label] = line.entry.value
    return out


def test_the_ontario_quarter() -> None:
    """120,000 at 13% and 350.40 of interest: line 101 = 120,350; 103 = 15,600; 104 = 50% of
    130 = 65; 105 = 15,665; 106 = 2,350.75; 109 = 13,314.25 owing on line 115."""
    prepared = prepare_gst(EXAMPLE)
    assert prepared.scope_problems == ()
    assert prepared.missing_inputs == ()
    assert prepared.warnings == ()
    expected = {
        "101": "120350",
        "103": "15600",
        "104": "65",
        "105": "15665",
        "106": "2350.75",
        "107": "0",
        "108": "2350.75",
        "109": "13314.25",
        "110": "0",
        "111": "0",
        "112": "0",
        "113 A": "13314.25",
        "205": "0",
        "405": "0",
        "113 B": "0",
        "113 C": "13314.25",
        "114": "0",
        "115": "13314.25",
    }
    assert values(prepared) == {k: Decimal(v) for k, v in expected.items()}
    assert prepared.expected_tax == Decimal(15600)


def test_a_refund(tmp_path: Path) -> None:
    """An annual GST filer with exports: 20,000 at 5% (1,000 collected), 30,000 zero-rated,
    4,200 of ITCs and 500 of instalments: 109 = −3,200, 113 A = 113 C = −3,700, a refund of
    3,700 on line 114."""
    path = write(
        tmp_path,
        registrant={"province": "AB"},
        period={"start": "2026-01-01", "end": "2026-12-31", "frequency": "annual"},
        revenue={"gst_5": 20000.0, "hst_13": 0.0, "zero_rated": 30000.0, "other": 0.0},
        tax={
            "collected": 1000.0,
            "input_tax_credits": 4200.0,
            "meals_entertainment_itcs_claimed_in_full": 0.0,
            "instalments": 500.0,
        },
    )
    got = values(prepare_gst(path))
    assert got["101"] == Decimal(50000)
    assert got["109"] == Decimal(-3200)
    assert got["113 C"] == Decimal(-3700)
    assert got["114"] == Decimal(3700)
    assert got["115"] == Decimal(0)


def test_nova_scotia_rate_change_in_the_period(tmp_path: Path) -> None:
    """Calendar 2025 in Nova Scotia: 30,000 at 15% before April 1 and 90,000 at 14% after,
    so 4,500 + 12,600 = 17,100 collected. Both rates were in force, so no warning."""
    path = write(
        tmp_path,
        registrant={"province": "NS"},
        period={"start": "2025-01-01", "end": "2025-12-31", "frequency": "annual"},
        revenue={"hst_13": 0.0, "hst_15": 30000.0, "hst_14": 90000.0, "other": 0.0},
        tax={"collected": 17100.0},
    )
    prepared = prepare_gst(path)
    assert prepared.expected_tax == Decimal(17100)
    assert prepared.warnings == ()
    assert values(prepared)["101"] == Decimal(120000)


def test_a_rate_no_province_charged(tmp_path: Path) -> None:
    """HST 14% before April 1, 2025: no province had it."""
    path = write(
        tmp_path,
        period={"start": "2024-01-01", "end": "2024-03-31"},
        revenue={"hst_13": 0.0, "hst_14": 1000.0},
        tax={"collected": 140.0},
    )
    (warning,) = prepare_gst(path).warnings
    assert "no province had that HST rate" in warning


def test_tax_collected_that_doesnt_match_the_revenue(tmp_path: Path) -> None:
    path = write(tmp_path, tax={"collected": 15500.0})
    (warning,) = prepare_gst(path).warnings
    assert "differs" in warning
    assert "-100.00" in warning


def test_line_101_is_rounded_to_the_dollar(tmp_path: Path) -> None:
    path = write(tmp_path, revenue={"other": 350.50})
    assert values(prepare_gst(path))["101"] == Decimal(120351)


def test_the_quick_method_needs_its_answers(tmp_path: Path) -> None:
    path = write(
        tmp_path, period={"method": "quick"}, tax={"meals_entertainment_itcs_claimed_in_full": 0.0}
    )
    with pytest.raises(InputError) as caught:
        prepare_gst(path)
    assert any("[quick] is required" in item for item in caught.value.problems)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"registrant": {"account": "000000000RC0001"}}, "GST/HST account number"),
        ({"tax": {"rebates": -1.0}}, "must not be negative"),
        ({"period": {"method": "simplified"}}, "period.method"),
        ({"period": {"start": "2026-04-01", "end": "2026-03-31"}}, "before period.start"),
        ({"revenue": {"surprise": 1.0}}, "unknown key 'surprise'"),
    ],
)
def test_input_checks(tmp_path: Path, changes: dict[str, dict[str, object]], message: str) -> None:
    path = write(tmp_path, **changes)
    with pytest.raises(InputError) as caught:
        prepare_gst(path)
    assert any(message in item for item in caught.value.problems)


def test_outputs(tmp_path: Path) -> None:
    prepared = prepare_gst(EXAMPLE)
    data = to_json(prepared)
    assert data["lines"]["115"] == {"rule": "gst.line_115", "state": "amount", "value": "13314.25"}
    html = worksheet_html(prepared)
    assert "Working paper: not a CRA form" in html
    assert "Instructions for preparing a GST/HST return" in html
    folder = tmp_path / "period"
    folder.mkdir()
    shutil.copy(EXAMPLE, folder / "gst-hst.toml")
    assert main(["gst-hst", str(folder)]) == 0
    assert (folder / "out" / "gst-hst.html").exists()
    assert (folder / "out" / "gst-hst.json").exists()


def test_due_dates(tmp_path: Path) -> None:
    """One month after a quarter ending March 31 (April 30); three months after an annual
    period ending December 31 (March 31)."""
    assert prepare_gst(EXAMPLE).due.isoformat() == "2026-04-30"
    path = write(
        tmp_path, period={"start": "2026-01-01", "end": "2026-12-31", "frequency": "annual"}
    )
    assert prepare_gst(path).due.isoformat() == "2027-03-31"


def test_period_length_must_match_the_frequency(tmp_path: Path) -> None:
    path = write(tmp_path, period={"start": "2026-01-01", "end": "2026-06-30"})
    with pytest.raises(InputError) as caught:
        prepare_gst(path)
    assert any("quarterly reporting period can't be 181 days" in p for p in caught.value.problems)


def test_the_assigned_reporting_period(tmp_path: Path) -> None:
    """Over $1.5 million last year: the CRA assigns quarterly, so an annual return is flagged;
    a quarterly one is fine; over $6 million needs monthly."""
    annual = {"start": "2026-01-01", "end": "2026-12-31", "frequency": "annual"}
    big = write(tmp_path, period={**annual, "previous_year_taxable_supplies": 2000000.0})
    (warning,) = [w for w in prepare_gst(big).warnings if "assigns" in w]
    assert "quarterly reporting period" in warning
    fine = write(tmp_path, period={"previous_year_taxable_supplies": 2000000.0})
    assert not [w for w in prepare_gst(fine).warnings if "assigns" in w]
    huge = write(tmp_path, period={"previous_year_taxable_supplies": 7000000.0})
    assert any("monthly reporting period" in w for w in prepare_gst(huge).warnings)
