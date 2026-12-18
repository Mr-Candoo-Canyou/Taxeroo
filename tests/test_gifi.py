# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the GIFI table (RC4088 Rev. 23, Appendix A) and RC4088's validity checks."""

from __future__ import annotations

import tomllib
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.gifi import (
    TEXT_CODES,
    GifiItem,
    GifiTableError,
    check,
    default_table_path,
    load_table,
    to_whole_dollars,
)


@pytest.fixture(scope="module")
def table() -> dict[str, GifiItem]:
    return load_table()


def test_table_matches_its_source_record(table: dict[str, GifiItem]) -> None:
    with (default_table_path().parent / "source.toml").open("rb") as f:
        source = tomllib.load(f)
    assert source["edition"] == "RC4088(E) Rev. 23"
    assert source["url"].startswith("https://www.canada.ca/")
    assert len(table) == source["item_count"] == 769


@pytest.mark.parametrize(
    ("code", "name"),
    [
        # The required items, named as RC4088 names them.
        ("2599", "Total assets"),
        ("3499", "Total liabilities"),
        ("3620", "Total shareholder equity"),
        ("3849", "Retained earnings/deficit – End"),
        ("8299", "Total revenue"),
        ("9368", "Total expenses"),
        ("9659", "Total farm revenue"),
        ("9898", "Total farm expenses"),
        ("9999", "Net income/loss after taxes and extraordinary items"),
        # RC4088's own examples.
        ("1001", "Cash"),
        ("9012", "Road costs"),
        # Items the MVP's Schedule 1 adjustments start from.
        ("8523", "Meals and entertainment"),
        ("8670", "Amortization of tangible assets"),
        ("9990", "Current income taxes (corporations only)"),
    ],
)
def test_key_items(table: dict[str, GifiItem], code: str, name: str) -> None:
    assert table[code].name == name


def test_codes_ascend_within_each_section(table: dict[str, GifiItem]) -> None:
    """RC4088 lists codes in ascending order within a section; a break means a typo."""
    by_section: dict[str, list[int]] = {}
    for item in table.values():
        by_section.setdefault(item.section, []).append(int(item.code))
    for section, codes in by_section.items():
        assert codes == sorted(codes), section


def test_schedules(table: dict[str, GifiItem]) -> None:
    assert table["3849"].schedule == "100"
    assert table["8000"].schedule == "125"
    assert all(i.schedule == "125" for c, i in table.items() if c in TEXT_CODES)


def test_marked_items(table: dict[str, GifiItem]) -> None:
    assert {c for c, i in table.items() if i.marked} == {"1787", "2920", "8237", "8242"}


def test_table_rejects_bad_rows(tmp_path: Path) -> None:
    (tmp_path / "source.toml").write_text(
        'items_file = "items.csv"\nitem_count = 1\n', encoding="utf-8"
    )
    header = "code,name,section,schedule,marked,note\n"
    path = tmp_path / "items.csv"
    path.write_text(header + "1001,Cash,Current assets,100,,\n", encoding="utf-8")
    assert list(load_table(path)) == ["1001"]
    for bad, message in [
        ("101,Cash,Current assets,100,,\n", "four digits"),
        ("1001, Cash,Current assets,100,,\n", "stray spaces"),
        ("1001,Cash,Assets,100,,\n", "unknown section"),
        ("1001,Cash,Current assets,200,,\n", "schedule"),
        ("1001,Cash,Current assets,100,x,\n", "marked"),
        ("1001,Cash,Current assets,100,,\n1001,Cash,Current assets,100,,\n", "duplicate"),
    ]:
        path.write_text(header + bad, encoding="utf-8")
        with pytest.raises(GifiTableError, match=message):
            load_table(path)
    path.write_text(header, encoding="utf-8")
    with pytest.raises(GifiTableError, match="0 items"):
        load_table(path)


@pytest.mark.parametrize(
    ("amount", "dollars"),
    [
        ("10500.75", 10501),  # RC4088: "report cash of $10,500.75 as 10501"
        ("10500.49", 10500),
        ("10500.50", 10501),  # halves away from zero: Taxeroo's choice
        ("-10500.50", -10501),
        ("-0.49", 0),
        ("0", 0),
    ],
)
def test_to_whole_dollars(amount: str, dollars: int) -> None:
    assert to_whole_dollars(Decimal(amount)) == dollars


# A fictional, consistent GIFI for a non-farming corporation.
VALID = {
    "1001": 20000,
    "1599": 20000,
    "2599": 20000,
    "2620": 5000,
    "3139": 5000,
    "3499": 5000,
    "3500": 100,
    "3600": 14900,
    "3620": 15000,
    "3660": 4900,
    "3680": 10000,
    "3849": 14900,
    "8000": 100000,
    "8299": 100000,
    "8518": 40000,
    "9367": 48000,
    "9368": 88000,
    "9369": 12000,
    "9970": 12000,
    "9990": 2000,
    "9999": 10000,
}


def checks(amounts: dict[str, int], table: dict[str, GifiItem]) -> set[str]:
    return {f.check for f in check(amounts, table)}


def test_valid_gifi_passes(table: dict[str, GifiItem]) -> None:
    assert check(VALID, table) == []


def test_findings_cite_rc4088(table: dict[str, GifiItem]) -> None:
    findings = check({**VALID, "2599": 1}, table)
    assert [f.check for f in findings] == ["balance_sheet"]
    assert "RC4088(E) Rev. 23" in findings[0].source
    assert "total assets = (equals) total liabilities + (plus) total equity" in findings[0].source


@pytest.mark.parametrize("code", ["2599", "3499", "3620", "8299", "9368", "3849", "9999"])
def test_required_items(table: dict[str, GifiItem], code: str) -> None:
    amounts = {c: a for c, a in VALID.items() if c != code}
    assert "required_item" in checks(amounts, table)


def test_required_item_may_be_nil(table: dict[str, GifiItem]) -> None:
    """RC4088: "The amount of a required item may be nil. If so, enter "0.""."""
    nil = {"2599": 0, "3499": 0, "3620": 0, "8299": 0, "9368": 0, "9999": 0}
    assert check(nil, table) == []


def test_farming_corporation_reports_farm_totals_instead(table: dict[str, GifiItem]) -> None:
    farm = {"2599": 0, "3499": 0, "3620": 0, "9370": 500, "9659": 500, "9660": 200}
    farm |= {"9898": 200, "9899": 300, "9970": 300, "9999": 300}
    assert check(farm, table) == []
    assert "required_item" in checks({c: a for c, a in farm.items() if c != "9659"}, table)


def test_whole_dollars_and_known_codes(table: dict[str, GifiItem]) -> None:
    assert "whole_dollars" in {f.check for f in check({**VALID, "1001": Decimal("1.50")}, table)}
    assert "known_code" in checks({**VALID, "1999": 1}, table)
    assert "known_code" in checks({**VALID, "0001": 1}, table)


@pytest.mark.parametrize(
    ("change", "failed"),
    [
        ({"9369": 11999}, "net_non_farming_income"),
        ({"9368": 87999}, "total_expenses"),
        ({"9970": 1}, "net_income_before_taxes"),
        ({"3849": 1}, "retained_earnings_end"),
        ({"3680": 1}, "net_income_to_retained_earnings"),
    ],
)
def test_equations(table: dict[str, GifiItem], change: dict[str, int], failed: str) -> None:
    assert failed in checks({**VALID, **change}, table)


def test_other_comprehensive_income_either_sign(table: dict[str, GifiItem]) -> None:
    """RC4088: 3680 "should be equal to item 9999 plus or minus item 9998"."""
    for net in (10500, 9500):
        assert "net_income_to_retained_earnings" not in checks(
            {**VALID, "9998": 500, "3680": net}, table
        )


def test_rc4088_appendix_examples(table: dict[str, GifiItem]) -> None:
    """Figures from RC4088's Appendix B and Appendix D, Example 1 (read 2026-12-18)."""
    # Appendix B, main statement: 9368 = 725,000 + 831,730; 9369 = 8299 - 9368.
    appendix_b = {"8299": 1511330, "8518": 725000, "9367": 831730, "9368": 1556730}
    appendix_b |= {"9369": -45400}
    # Appendix D, Example 1: assets 64,434 = liabilities 111,435 + equity (47,001);
    # retained earnings (52,547) + net income 4,046 = (48,501).
    appendix_d = {"2599": 64434, "3499": 111435, "3620": -47001, "3600": -48501}
    appendix_d |= {"3660": -52547, "3680": 4046, "3849": -48501, "9999": 4046}
    found = checks(appendix_b | appendix_d, table)
    assert found.isdisjoint(
        {
            "balance_sheet",
            "net_non_farming_income",
            "total_expenses",
            "retained_earnings_end",
            "net_income_to_retained_earnings",
            "whole_dollars",
            "known_code",
            "required_item",
        }
    ), found
