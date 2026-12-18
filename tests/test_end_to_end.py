# SPDX-License-Identifier: GPL-3.0-or-later
"""Regression tests: every fictional return in examples/ against its expected.toml.

Each expected.toml was worked by hand (expected.md, with sources) and checked by an
independent calculation that didn't see Taxeroo's code. Values are compared to the cent.
"""

from __future__ import annotations

import tomllib
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from taxeroo.prepare import prepare

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
CASES = sorted(p.parent.name for p in EXAMPLES.glob("*/expected.toml"))


def test_every_example_has_expected_results() -> None:
    folders = sorted(p.parent.name for p in EXAMPLES.glob("*/return.toml"))
    assert folders == CASES
    assert len(CASES) >= 4


@pytest.mark.parametrize("case", CASES)
def test_example_matches_hand_worked_results(case: str) -> None:
    folder = EXAMPLES / case
    with (folder / "expected.toml").open("rb") as f:
        expected = tomllib.load(f)
    prepared = prepare(folder / "return.toml", folder / "trial-balance.csv")
    assert prepared.scope_problems == ()
    assert prepared.missing_inputs == ()
    assert prepared.gifi_findings == ()
    values = {t.rule: t.value for t in prepared.trace}
    for rule, amount in expected["lines"].items():
        value = values[rule]
        assert isinstance(value, Decimal), (rule, value)
        assert value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) == Decimal(amount), rule
    for code, amount in expected["gifi"].items():
        assert prepared.statements.amounts[code] == amount, code
