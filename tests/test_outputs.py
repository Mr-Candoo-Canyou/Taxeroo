# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the end-to-end pipeline, due dates, JSON, the worksheet and the command line."""

from __future__ import annotations

import datetime as dt
import json
import shutil
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo import cli, dates
from taxeroo.prepare import Prepared, prepare
from taxeroo.render import to_json, worksheet_html

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "nunavut-services"


@pytest.fixture(scope="module")
def prepared() -> Prepared:
    return prepare(EXAMPLE / "return.toml", EXAMPLE / "trial-balance.csv")


@pytest.mark.parametrize(
    ("year_end", "due"),
    [
        # T4012 (2025), "Before you start": the guide's own filing-deadline examples.
        ("2026-03-31", "2026-09-30"),
        ("2026-06-30", "2026-12-31"),
        ("2026-08-31", "2027-02-28"),
        ("2026-09-23", "2027-03-23"),
        ("2026-10-02", "2027-04-02"),
    ],
)
def test_filing_due_dates_match_the_guide(year_end: str, due: str) -> None:
    assert dates.filing_due(dt.date.fromisoformat(year_end)) == dt.date.fromisoformat(due)


def test_balance_due_dates() -> None:
    end = dt.date(2026, 12, 31)
    assert dates.balance_due(end) == dt.date(2027, 2, 28)
    assert dates.balance_due(end, three_months=True) == dt.date(2027, 3, 31)
    assert dates.add_months(dt.date(2027, 11, 30), 3) == dt.date(2028, 2, 29)  # leap year


def test_pipeline_results(prepared: Prepared) -> None:
    values = {line.entry.rule: line.entry.value for line in prepared.t2}
    assert values["t2.line_700"] == Decimal("6969.60")
    assert values["t2.line_760"] == Decimal("2323.20")
    assert values["t2.balance"] == Decimal("3292.80")
    assert prepared.missing_inputs == ()
    assert prepared.scope_problems == ()
    assert prepared.gifi_findings == ()
    assert prepared.filing_due == dt.date(2027, 6, 30)


def without_schedule8(tmp_path: Path) -> Path:
    shutil.copy(EXAMPLE / "trial-balance.csv", tmp_path / "trial-balance.csv")
    text = (EXAMPLE / "return.toml").read_text(encoding="utf-8")
    text = text[: text.index("[schedule8]")] + text[text.index("[payments]") :]
    (tmp_path / "return.toml").write_text(text, encoding="utf-8")
    return tmp_path


def test_missing_inputs_are_collected(tmp_path: Path) -> None:
    folder = without_schedule8(tmp_path)
    p = prepare(folder / "return.toml", folder / "trial-balance.csv")
    assert p.missing_inputs == ("schedule8.classes",)


def test_json(prepared: Prepared) -> None:
    data = json.loads(json.dumps(to_json(prepared)))
    assert data["format"] == "taxeroo-results/1"
    assert data["notice"] == "Working paper: not a CRA form. Do not file."
    line_700 = data["trace"]["t2.line_700"]
    assert line_700["state"] == "amount"
    assert Decimal(line_700["value"]) == Decimal("6969.60")
    assert line_700["basis"] == "stated"  # page 8 of the T2 form: amount I minus amount K
    assert data["trace"]["t2.line_890"]["basis"] == "inferred"
    assert Decimal(line_700["rules_used"]["t2.line_550"]) == Decimal("29427.20")
    assert data["lines"]["t2"]["t2.line_700"] == {"line": "700"}
    rate = data["trace"]["t2.line_550"]["parameters_used"][0]
    assert rate["key"] == "ca/basic_rate"
    assert rate["segments"][0]["value"] == "0.38"
    assert data["gifi"]["amounts"]["2599"] == 107391
    assert data["gifi"]["rounding_adjustments"][0]["code"] == "2621"
    assert data["schedule141"]["302"] is True
    assert data["due_dates"]["filing"] == "2027-06-30"
    assert all(src["url"].startswith("https://") for src in line_700["sources"])


def test_worksheet(prepared: Prepared) -> None:
    html = worksheet_html(prepared, generated=dt.date(2026, 12, 18))
    assert "Working paper: not a CRA form. Do not file." in html
    assert "6,969.60" in html
    assert "3,292.80" in html
    assert 'class="tag"' in html
    assert "Prepared by Taxeroo 0.0.1 on 2026-12-18" in html
    assert "2027-06-30" in html


def test_worksheet_escapes_user_text(tmp_path: Path) -> None:
    shutil.copy(EXAMPLE / "trial-balance.csv", tmp_path / "trial-balance.csv")
    text = (EXAMPLE / "return.toml").read_text(encoding="utf-8")
    text = text.replace('"Example Northern Services Ltd."', '"<script>alert(1)</script> Ltd."')
    (tmp_path / "return.toml").write_text(text, encoding="utf-8")
    p = prepare(tmp_path / "return.toml", tmp_path / "trial-balance.csv")
    html = worksheet_html(p)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_missing_inputs_shown_in_worksheet(tmp_path: Path) -> None:
    folder = without_schedule8(tmp_path)
    html = worksheet_html(prepare(folder / "return.toml", folder / "trial-balance.csv"))
    assert "Missing answers" in html
    assert "schedule8.classes" in html


def test_cli_writes_both_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "out"
    code = cli.main(["prepare", str(EXAMPLE), "--out", str(out)])
    assert code == 0
    assert (out / "worksheet.html").read_text(encoding="utf-8").startswith("<!doctype html>")
    data = json.loads((out / "results.json").read_text(encoding="utf-8"))
    assert data["trace"]["t2.balance"]["value"] == "3292.8"
    assert "3,292.80" in capsys.readouterr().out


def test_cli_reports_input_problems(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    shutil.copy(EXAMPLE / "trial-balance.csv", tmp_path / "trial-balance.csv")
    text = (EXAMPLE / "return.toml").read_text(encoding="utf-8").replace('"NU"', '"XX"')
    (tmp_path / "return.toml").write_text(text, encoding="utf-8")
    assert cli.main(["prepare", str(tmp_path)]) == 1
    assert "corporation.jurisdiction must be one of" in capsys.readouterr().err


def test_cli_rejects_a_malformed_fact() -> None:
    with pytest.raises(SystemExit):
        cli.main(["prepare", str(EXAMPLE), "--set", "no-equals-sign"])


def test_schedule8_in_outputs(prepared: Prepared) -> None:
    data = to_json(prepared)
    assert data["schedule8_classes"] == [
        {
            "class": "8",
            "columns": {
                "2": "36000",
                "3": "0",
                "4": "0",
                "5": "0",
                "9": "0",
                "10": "36000",
                "15": "0",
                "16": "0",
                "17": "0",
                "18": "0.2",
                "19": "0",
                "20": "0",
                "21": "7200",
                "22": "28800",
            },
            "note": "Maximum CCA claimed.",
        }
    ]
    html = worksheet_html(prepared)
    assert "Schedule 8: capital cost allowance" in html
    assert "28,800.00" in html
