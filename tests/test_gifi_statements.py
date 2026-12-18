# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for building Schedules 100 and 125 from a trial balance."""

from __future__ import annotations

import random
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.gifi import GifiItem, check, load_table
from taxeroo.gifi_statements import RoundingAdjustment, UnsupportedItems, build
from taxeroo.inputs import Account, TrialBalance, read_trial_balance

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "nunavut-services"


@pytest.fixture(scope="module")
def table() -> dict[str, GifiItem]:
    return load_table()


def tb(*rows: tuple[str, str]) -> TrialBalance:
    return TrialBalance(
        tuple(Account(str(i), f"Account {i}", code, Decimal(b)) for i, (code, b) in enumerate(rows))
    )


def test_example_statements_worked_by_hand(table: dict[str, GifiItem]) -> None:
    s = build(read_trial_balance(EXAMPLE / "trial-balance.csv"), table)
    # Balance sheet. Cash 72,090.80 rounds to 72,091; accounts payable 6,200.40 rounds to
    # 6,200; office supplies 3,110.60 rounds to 3,111. Assets then exceed liabilities plus
    # equity by $1, and the largest remainder in the right direction is accounts payable
    # (0.40, tied with office supplies; the lower code goes first), so it becomes 6,201.
    assert s.schedule("100") == {
        "1002": 72091,
        "1062": 12500,
        "1484": 1800,
        "1599": 86391,
        "1740": 30000,
        "1741": -9000,
        "2008": 30000,
        "2009": -9000,
        "2599": 107391,
        "2621": 6201,
        "2680": 3500,
        "2781": 10000,
        "3139": 19701,
        "3499": 19701,
        "3500": 100,
        "3600": 87590,
        "3620": 87690,
        "3640": 107391,
        "3660": 20000,
        "3680": 67590,
        "3849": 87590,
    }
    # Income statement: 250,000 of revenue; operating expenses 172,910 after rounding;
    # net income before tax 77,090; current income taxes 9,500.
    assert s.schedule("125") == {
        "8000": 250000,
        "8089": 250000,
        "8299": 250000,
        "8523": 2400,
        "8622": 9600,
        "8670": 6000,
        "8715": 800,
        "8761": 350,
        "8811": 3111,
        "8862": 4500,
        "8911": 24000,
        "9066": 120000,
        "9225": 2149,
        "9367": 172910,
        "9368": 172910,
        "9369": 77090,
        "9970": 77090,
        "9990": 9500,
        "9999": 67590,
    }
    assert s.adjustments == (RoundingAdjustment("2621", Decimal("6200.40"), 6200, 6201),)
    assert check(s.amounts, table) == []


def test_signs_follow_rc4088(table: dict[str, GifiItem]) -> None:
    s = build(
        tb(
            ("1001", "1000.00"),
            ("1741", "-300.00"),  # accumulated amortization: in brackets
            ("1740", "800.00"),
            ("2621", "-200.00"),  # liability: credit in the books, positive on the GIFI
            ("3660", "500.00"),  # opening deficit: debit, so negative
            ("3701", "100.00"),  # cash dividends declared: reduce retained earnings
            ("8000", "-5000.00"),  # revenue: positive
            ("9060", "3000.00"),  # expense: positive
            ("9990", "100.00"),
        ),
        table,
    )
    a = s.amounts
    assert (a["1741"], a["2621"], a["3660"], a["3701"]) == (-300, 200, -500, -100)
    assert (a["8000"], a["9060"], a["9999"]) == (5000, 3000, 1900)
    assert a["3849"] == -500 + 1900 - 100 == a["3600"]
    assert check(a, table) == []


def test_unsupported_and_computed_items_are_refused(table: dict[str, GifiItem]) -> None:
    with pytest.raises(UnsupportedItems) as e:
        build(
            tb(
                ("8300", "1"),
                ("9370", "-1"),
                ("9975", "1"),
                ("7000", "-1"),
                ("3545", "-1"),
                ("3600", "1"),
                ("3849", "-1"),
            ),
            table,
        )
    text = " | ".join(e.value.problems)
    for expected in [
        "inventory",
        "farming",
        "extraordinary",
        "other comprehensive income",
        "partnership",
        "3600 Retained earnings/deficit is computed",
        "3849",
    ]:
        assert expected in text


AMOUNT_CODES = [
    "1001", "1062", "1484", "1740", "1741", "1774", "1775", "2012", "2181", "2621", "2680",
    "2781", "3141", "3500", "3660", "3701", "8000", "8020", "8230", "8320", "8340", "8521",
    "8670", "8710", "8811", "8862", "8911", "9060", "9225", "9990",
]  # fmt: skip


@pytest.mark.parametrize("seed", range(300))
def test_rounding_invariants_on_random_books(table: dict[str, GifiItem], seed: int) -> None:
    """Any balanced trial balance gives statements that pass RC4088's checks, with every
    item within one dollar of its exact amount."""
    rng = random.Random(seed)
    codes = rng.sample(AMOUNT_CODES, rng.randint(2, len(AMOUNT_CODES)))
    rows = [(c, str(Decimal(rng.randint(-5_000_000, 5_000_000)) / 100)) for c in codes[1:]]
    plug = -sum(Decimal(b) for _, b in rows)
    s = build(tb((codes[0], str(plug)), *rows), table)
    assert check(s.amounts, table) == []
    for code, exact in s.exact.items():
        assert abs(s.amounts[code] - exact) <= 1, code
    assert len(s.adjustments) == len({a.code for a in s.adjustments})
