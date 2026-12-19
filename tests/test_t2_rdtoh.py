# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for taxable dividends paid (Schedule 3, Part 3), the refundable dividend tax on hand
(T2 lines 520 to 575) and the dividend refund (amounts CC, FF and II, line 784). Fictional
figures, worked by hand from the T2 page 7 formulas in docs/research/investment-income.md,
section 5.

The base case is 77,440 of active business income plus 10,000 of Canadian interest in
Nunavut, calendar 2026: line 450 = 30 2/3% × 10,000 = 3,066.67, line 770 = 10,836.27 +
3,523.20 = 14,359.47, and 6,000 of instalments."""

from __future__ import annotations

import datetime as dt
import shutil
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.data_files import load_all
from taxeroo.engine import Engine, MissingInput, TaxYear
from taxeroo.inputs import InputError, Schedule2, Schedule3, Schedule4, read_return
from taxeroo.prepare import prepare
from taxeroo.t2.rules import ruleset

ROOT = Path(__file__).resolve().parent.parent
PARAMETERS = load_all(ROOT / "data")
RULES = ruleset()
CALENDAR_2026 = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 12, 31))
TINY = Decimal("1e-18")
REFUND_RATE = Decimal(115) / 300  # 38 1/3%
LINE_450 = Decimal(10000) * 92 / 300  # 3,066.67
BASE: dict[str, object] = {
    "status.ccpc_throughout_year": True,
    "status.associated_or_related": False,
    "status.first_return": False,
    "status.personal_services_business": False,
    "status.taxable_capital_over_10_million": False,
    "status.investment_income_over_50000_last_year": False,
    "status.specified_corporate_income": False,
    "corporation.jurisdiction": "NU",
    "schedule8.classes": (),
    "schedule4": Schedule4((), None),
    "schedule2": Schedule2(Decimal(0), (), None),
    "schedule7.related_expenses": Decimal(0),
    "gifi.9999": Decimal(87440),
    "gifi.8094": Decimal(10000),
    "gifi.2599": Decimal(250000),
    "gifi.8299": Decimal(400000),
    "payments.instalments": Decimal(6000),
}


def schedule3(
    paid: str = "0",
    eligible: str = "0",
    erdtoh: str = "0",
    nerdtoh: str = "0",
    erdtoh_refund: str = "0",
    nerdtoh_refund: str = "0",
) -> Schedule3:
    return Schedule3(
        *(Decimal(v) for v in (paid, eligible, erdtoh, nerdtoh, erdtoh_refund, nerdtoh_refund))
    )


def engine(sch3: Schedule3 | None, **changes: object) -> Engine:
    facts = {**BASE, **changes}
    if sch3 is not None:
        facts["schedule3"] = sch3
    return Engine(RULES, CALENDAR_2026, facts, PARAMETERS)


def amount(e: Engine, rule: str) -> Decimal:
    value = e.evaluate(rule)
    assert isinstance(value, Decimal), (rule, value)
    return value


def close(value: Decimal, expected: Decimal | str) -> bool:
    return abs(value - Decimal(expected)) < TINY


def test_rate_is_38_and_a_third_percent() -> None:
    assert close(PARAMETERS["ca/dividend_refund_rate"].values[-1].value, REFUND_RATE)


def test_dividends_within_nerdtoh() -> None:
    """6,000 of non-eligible dividends and 1,000 of NERDTOH brought forward: line 545 =
    1,000 + 3,066.67 = 4,066.67; DD = 38 1/3% × 6,000 = 2,300 = FF = line 784. Credits
    2,300 + 6,000; balance 14,359.47 − 8,300 = 6,059.47."""
    e = engine(schedule3(paid="6000", nerdtoh="1000"))
    assert amount(e, "sch3.line_470") == Decimal(6000)
    assert amount(e, "t2.line_535") == Decimal(1000)
    assert close(amount(e, "t2.line_545"), Decimal(1000) + LINE_450)
    assert amount(e, "t2.line_530") == Decimal(0)
    assert close(amount(e, "t2.dividend_refund_ff"), "2300")
    assert amount(e, "t2.dividend_refund_cc") == Decimal(0)
    assert amount(e, "t2.dividend_refund_ii") == Decimal(0)
    assert close(amount(e, "t2.line_784"), "2300")
    assert close(amount(e, "t2.line_890"), "8300")
    assert round(amount(e, "t2.balance"), 2) == Decimal("6059.47")


def test_dividends_beyond_nerdtoh_draw_on_erdtoh() -> None:
    """30,000 of non-eligible dividends: DD = 11,500; FF = line 545 = 4,066.67; GG = 7,433.33;
    with 2,000 of ERDTOH brought forward, HH = 2,000, so II = 2,000; line 784 = 6,066.67."""
    e = engine(schedule3(paid="30000", erdtoh="2000", nerdtoh="1000"))
    assert close(amount(e, "t2.dividend_refund_ff"), Decimal(1000) + LINE_450)
    assert amount(e, "t2.dividend_refund_ii") == Decimal(2000)
    assert close(amount(e, "t2.line_784"), Decimal(3000) + LINE_450)
    assert round(amount(e, "t2.line_784"), 2) == Decimal("6066.67")


def test_last_years_refunds_reduce_the_balances() -> None:
    """NERDTOH 5,000 less last year's refund of 1,500, plus line 450: 6,566.67. ERDTOH 800
    less 300: 500."""
    e = engine(schedule3(erdtoh="800", nerdtoh="5000", erdtoh_refund="300", nerdtoh_refund="1500"))
    assert close(amount(e, "t2.line_545"), Decimal(3500) + LINE_450)
    assert amount(e, "t2.line_530") == Decimal(500)
    assert amount(e, "t2.line_784") == Decimal(0)


def test_balances_are_not_negative() -> None:
    e = engine(schedule3(nerdtoh="-200", erdtoh="100", erdtoh_refund="300"))
    assert amount(e, "t2.line_535") == Decimal(0)
    assert amount(e, "t2.line_530") == Decimal(0)
    assert close(amount(e, "t2.line_545"), LINE_450)


def test_dividends_from_business_income_alone_get_no_refund() -> None:
    """An owner-manager's usual case: no investment income and no RDTOH, so 10,000 of
    dividends bring no refund."""
    e = engine(schedule3(paid="10000"), **{"gifi.9999": Decimal(77440), "gifi.8094": Decimal(0)})
    assert amount(e, "t2.line_450") == Decimal(0)
    assert amount(e, "t2.line_545") == Decimal(0)
    assert amount(e, "t2.line_784") == Decimal(0)
    assert amount(e, "t2.balance") == Decimal("6969.60") + Decimal("2323.20") - Decimal(6000)


def test_eligible_dividends_draw_on_erdtoh_first() -> None:
    """6,000 of eligible dividends with 3,000 of ERDTOH: AA = 2,300 = CC. With last year's
    GRIP of 10,000 nothing is excessive (Schedule 53 and 55 are tested in test_t2_grip)."""
    e = engine(schedule3(paid="6000", eligible="6000", erdtoh="3000"))
    assert close(amount(e, "t2.dividend_refund_cc"), "2300")
    assert amount(e, "t2.dividend_refund_ff") == Decimal(0)
    assert close(amount(e, "t2.line_784"), "2300")


def test_without_schedule3() -> None:
    """No dividends declared: line 784 is nil and the balances aren't needed. Dividends
    declared in the books: line 784 needs [schedule3]."""
    e = engine(None)
    assert amount(e, "t2.line_784") == Decimal(0)
    assert e.evaluate("t2.line_545") == MissingInput(("schedule3",))
    declared = engine(None, **{"gifi.3700": Decimal(5000)})
    assert declared.evaluate("t2.line_784") == MissingInput(("schedule3",))
    assert declared.evaluate("t2.balance") == MissingInput(("schedule3",))


def _example(tmp_path: Path, section: str) -> Path:
    example = ROOT / "examples" / "nunavut-services"
    for name in ("return.toml", "trial-balance.csv"):
        shutil.copy(example / name, tmp_path / name)
    rows = [
        "1050,Savings account,1002,5000.00",
        "4100,Interest on savings,8094,-10000.00",
        "3200,Dividends declared,3700,5000.00",
    ]
    with (tmp_path / "trial-balance.csv").open("a", encoding="utf-8") as f:
        f.write("\n".join(rows) + "\n")
    with (tmp_path / "return.toml").open("a", encoding="utf-8") as f:
        f.write("\n[schedule7]\nrelated_expenses = 0.00\n" + section)
    return tmp_path


SECTION = """
[schedule3]
taxable_dividends_paid = 5000.00
eligible_dividends_paid = 0.00
erdtoh_end_of_previous_year = 0.00
nerdtoh_end_of_previous_year = 0.00
erdtoh_refund_previous_year = 0.00
nerdtoh_refund_previous_year = 0.00
"""


def test_a_return_with_a_dividend_refund_end_to_end(tmp_path: Path) -> None:
    """The nunavut-services example with 10,000 of interest and 5,000 of dividends paid:
    line 545 = 3,066.67, line 784 = 38 1/3% × 5,000 = 1,916.67, and the balance owing is
    8,359.47 − 1,916.67 = 6,442.80."""
    folder = _example(tmp_path, SECTION)
    prepared = prepare(folder / "return.toml", folder / "trial-balance.csv")
    assert prepared.scope_problems == ()
    assert prepared.missing_inputs == ()
    assert prepared.gifi_findings == ()
    assert prepared.notices == ()
    values = {t.rule: t.value for t in prepared.trace}
    for rule, expected in (
        ("t2.line_545", "3066.67"),
        ("t2.line_784", "1916.67"),
        ("t2.balance", "6442.80"),
    ):
        value = values[rule]
        assert isinstance(value, Decimal)
        assert round(value, 2) == Decimal(expected), rule
    labels = [line.label for line in prepared.t2]
    assert labels.index("Sch. 3, 460") < labels.index("545") < labels.index("784")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("eligible_dividends_paid = 6000.00", "can't be more than taxable_dividends_paid"),
        ("erdtoh_refund_previous_year = -1.00", "must not be negative"),
        ("surprise = 1", "surprise"),
    ],
)
def test_schedule3_input_checks(tmp_path: Path, change: str, message: str) -> None:
    key = change.split(" = ")[0]
    lines = [line for line in SECTION.splitlines() if not line.startswith(key + " ")]
    folder = _example(tmp_path, "\n".join([*lines, change]) + "\n")
    with pytest.raises(InputError) as caught:
        read_return(folder / "return.toml")
    assert any(message in item for item in caught.value.problems)
