# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the GST/HST quick method (taxeroo.gst.quick), from RC4058 (Rev. 25) and its
remittance tables (data/gst-quick/). Figures worked by hand; the first case is RC4058's own
example."""

from __future__ import annotations

import tomllib
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.gst.prepare import prepare_gst
from taxeroo.gst.quick import DATA, rows_used, tables
from taxeroo.inputs import InputError

ROOT = Path(__file__).resolve().parent.parent


def period(
    tmp_path: Path,
    *,
    province: str = "ON",
    start: str = "2026-01-01",
    end: str = "2026-03-31",
    revenue: dict[str, str] | None = None,
    capital_itcs: str = "0.00",
    meals: str = "0.00",
    business: str = "services",
    credit: bool = True,
    earlier: str = "0.00",
    over: bool = False,
    excluded: bool = False,
) -> Path:
    amounts = {"gst_5": "0.00", "hst_13": "0.00", "hst_14": "0.00", "hst_15": "0.00"}
    amounts |= revenue or {}
    text = f"""format_version = 1
[registrant]
name = "Example Quick Ltd."
account = "000000000RT0001"
province = "{province}"
[period]
start = {start}
end = {end}
method = "quick"
frequency = "quarterly"
[revenue]
{chr(10).join(f"{k} = {v}" for k, v in amounts.items())}
zero_rated = 0.00
exempt = 0.00
other = 0.00
[tax]
collected = 0.00
input_tax_credits = {capital_itcs}
meals_entertainment_itcs_claimed_in_full = {meals}
other_additions = 0.00
other_deductions = 0.00
instalments = 0.00
rebates = 0.00
real_property = 0.00
self_assessed = 0.00
[quick]
business_type = "{business}"
credit_eligible = {str(credit).lower()}
eligible_revenue_earlier_this_fiscal_year = {earlier}
revenue_over_400000 = {str(over).lower()}
excluded_profession = {str(excluded).lower()}
"""
    path = tmp_path / "gst-hst.toml"
    path.write_text(text, encoding="utf-8")
    return path


def lines(path: Path) -> dict[str, Decimal]:
    prepared = prepare_gst(path)
    out = {}
    for line in prepared.lines:
        assert isinstance(line.entry.value, Decimal), (line.label, line.entry.value)
        out[line.label] = line.entry.value
    return out


def cents(value: Decimal) -> Decimal:
    return round(value, 2)


def test_the_tables_are_complete() -> None:
    cells, columns = tables()
    assert len(cells) == 32
    assert columns["ON"] == 2
    assert columns["NS"] == 3
    assert columns["PE"] == 4
    assert columns["AB"] == 1
    with (DATA / "source.toml").open("rb") as f:
        assert tomllib.load(f)["edition"] == "RC4058(E) Rev. 25"


def test_rc4058_lumber_yard_example(tmp_path: Path) -> None:
    """Al and Bob's Lumber Yard, Hamilton, Ontario (goods for resale): 9,000 of Manitoba
    sales and 36,000 of Ontario sales including tax; line 101 = 45,000; Ontario sales × 4.4%
    = 1,584 on line 103; the 2.8% credit on the Manitoba sales, 252, on line 106; 1% of the
    first 30,000, 300, on line 107; remittance 1,032. Revenue without tax is entered as
    8,571.43 and 31,858.41, so the figures agree to the cent after rounding."""
    path = period(
        tmp_path,
        business="goods_for_resale",
        revenue={"gst_5": "8571.43", "hst_13": "31858.41"},
    )
    got = lines(path)
    assert got["101"] == Decimal(45000)
    assert cents(got["103"]) == Decimal("1584.00")
    assert cents(got["106"]) == Decimal("252.00")
    assert got["107"] == Decimal(300)
    assert cents(got["109"]) == Decimal("1032.00")
    assert cents(got["115"]) == Decimal("1032.00")


def test_an_ontario_service_business(tmp_path: Path) -> None:
    """30,000 at 13% is 33,900 with tax; 8.8% of it is 2,983.20; capital ITCs of 130 and the
    1% credit on 30,000 (300) leave 2,553.20."""
    path = period(tmp_path, revenue={"hst_13": "30000.00"}, capital_itcs="130.00")
    got = lines(path)
    assert got["101"] == Decimal(33900)
    assert got["103"] == Decimal("2983.200")
    assert got["106"] == Decimal(130)
    assert got["107"] == Decimal(300)
    assert got["109"] == Decimal("2553.20")


def test_the_credit_uses_what_is_left_of_30000(tmp_path: Path) -> None:
    """25,000 used in earlier periods of the fiscal year: 1% of the remaining 5,000 = 50."""
    path = period(tmp_path, revenue={"hst_13": "30000.00"}, earlier="25000.00")
    assert lines(path)["107"] == Decimal(50)
    assert lines(period(tmp_path, revenue={"hst_13": "30000.00"}, credit=False))["107"] == 0


def test_the_90_percent_rule(tmp_path: Path) -> None:
    """95,000 at 13% (107,350 with tax) and 5,000 at 5% (5,250): over 95% of eligible supplies
    are in a participating province with one HST rate, so the 13% row applies to all:
    8.8% × 112,600 = 9,908.80 (row by row it would be 9,541.30)."""
    path = period(tmp_path, revenue={"hst_13": "95000.00", "gst_5": "5000.00"})
    assert lines(path)["103"] == Decimal("9908.800")
    zero = Decimal(0)
    rows = rows_used({"gst_5": Decimal(20), "hst_13": Decimal(80), "hst_14": zero, "hst_15": zero})
    assert rows == {"gst_5": "gst_5", "hst_13": "hst_13", "hst_14": "hst_14", "hst_15": "hst_15"}


def test_nova_scotia_uses_column_3(tmp_path: Path) -> None:
    """10,000 at 14% is 11,400 with tax; a Nova Scotia service business remits 9.4%: 1,071.60."""
    path = period(tmp_path, province="NS", revenue={"hst_14": "10000.00"}, credit=False)
    assert lines(path)["103"] == Decimal("1071.600")


@pytest.mark.parametrize(
    ("changes", "problem"),
    [
        ({"excluded": True}, "isn't available for bookkeeping"),
        ({"over": True}, "$400,000 or less"),
        ({"start": "2025-01-01", "end": "2025-03-31"}, "weren't researched"),
    ],
)
def test_who_can_use_it(tmp_path: Path, changes: dict[str, object], problem: str) -> None:
    path = period(tmp_path, revenue={"hst_13": "1000.00"}, **changes)  # type: ignore[arg-type]
    assert any(problem in p for p in prepare_gst(path).scope_problems)


def test_no_operating_itcs(tmp_path: Path) -> None:
    path = period(tmp_path, revenue={"hst_13": "1000.00"}, meals="10.00")
    with pytest.raises(InputError) as caught:
        prepare_gst(path)
    assert any("must be 0 under the quick method" in p for p in caught.value.problems)
