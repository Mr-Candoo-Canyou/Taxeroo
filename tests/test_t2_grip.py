# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the general rate income pool (Schedule 53, Part 1) and Part III.1 tax on an
excessive eligible dividend designation (Schedule 55, Part 1; T2 line 710). Fictional
figures, worked by hand from the forms (docs/research/investment-income.md, section 8).

The base case is 600,000 of active business income in Nunavut, calendar 2026: line 150 =
600,000 − 500,000 = 100,000 taxed at the general rate, line 190 = 72% of it = 72,000. Last
year's GRIP was 10,000 and 5,000 of eligible dividends were paid last year, so GRIP at the
end of this year is 10,000 + 72,000 − 5,000 = 77,000."""

from __future__ import annotations

import datetime as dt
import shutil
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.data_files import load_all
from taxeroo.engine import Engine, MissingInput, TaxYear, Unsupported
from taxeroo.inputs import InputError, Schedule2, Schedule3, Schedule4, Schedule53, read_return
from taxeroo.prepare import prepare
from taxeroo.t2.rules import ruleset

ROOT = Path(__file__).resolve().parent.parent
PARAMETERS = load_all(ROOT / "data")
RULES = ruleset()
CALENDAR_2026 = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 12, 31))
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
    "gifi.9999": Decimal(600000),
    "gifi.2599": Decimal(900000),
    "gifi.8299": Decimal(2000000),
    "payments.instalments": Decimal(0),
    "schedule53": Schedule53(Decimal(10000), Decimal(5000), Decimal(0)),
}


def dividends(eligible: str, paid: str | None = None) -> Schedule3:
    zero = Decimal(0)
    return Schedule3(Decimal(paid or eligible), Decimal(eligible), zero, zero, zero, zero)


def engine(**changes: object) -> Engine:
    facts = {**BASE, **{k.replace("__", "."): v for k, v in changes.items()}}
    return Engine(
        RULES, CALENDAR_2026, {k: v for k, v in facts.items() if v is not None}, PARAMETERS
    )


def amount(e: Engine, rule: str) -> Decimal:
    value = e.evaluate(rule)
    assert isinstance(value, Decimal), (rule, value)
    return value


def test_the_general_rate_factor_and_part_iii_1_rate() -> None:
    assert PARAMETERS["ca/general_rate_factor"].values[-1].value == Decimal("0.72")
    assert PARAMETERS["ca/part_iii_1_tax_rate"].values[-1].value == Decimal("0.20")


def test_grip_at_the_end_of_the_year() -> None:
    e = engine()
    expected = {
        "sch53.line_100": "10000",
        "sch53.line_110": "600000",
        "sch53.line_130": "500000",
        "sch53.line_140": "0",
        "sch53.line_150": "100000",
        "sch53.line_190": "72000",
        "sch53.line_300": "5000",
        "sch53.line_310": "0",
        "sch53.line_590": "77000",
    }
    assert {k: amount(e, k) for k in expected} == {k: Decimal(v) for k, v in expected.items()}


def test_eligible_dividends_within_grip() -> None:
    e = engine(schedule3=dividends("50000"))
    assert amount(e, "sch55.line_160") == Decimal(77000)
    assert amount(e, "sch55.amount_a") == Decimal(0)
    assert amount(e, "t2.line_710") == Decimal(0)


def test_an_excessive_designation() -> None:
    """90,000 of eligible dividends against 77,000 of GRIP: 13,000 is excessive, and Part
    III.1 tax is 20% of it, 2,600, added to line 770."""
    e = engine(schedule3=dividends("90000"))
    assert amount(e, "sch55.amount_a") == Decimal(13000)
    assert amount(e, "t2.line_710") == Decimal(2600)
    assert amount(e, "t2.line_770") == sum(
        (amount(e, r) for r in ("t2.line_700", "t2.line_760")), Decimal(2600)
    )


def test_investment_income_doesnt_add_to_grip() -> None:
    """10,000 of interest on top: line 140 takes it out, so line 150 is still 100,000."""
    e = engine(
        gifi__9999=Decimal(610000),
        gifi__8094=Decimal(10000),
        schedule7__related_expenses=Decimal(0),
    )
    assert amount(e, "sch53.line_140") == Decimal(10000)
    assert amount(e, "sch53.line_150") == Decimal(100000)


def test_last_years_excessive_designation_is_added_back() -> None:
    """Line 310 is subtracted from line 300: 10,000 + 72,000 − (5,000 − 2,000) = 79,000."""
    e = engine(schedule53=Schedule53(Decimal(10000), Decimal(5000), Decimal(2000)))
    assert amount(e, "sch53.line_590") == Decimal(79000)


def test_a_negative_grip() -> None:
    """Last year's GRIP −90,000: this year's is −23,000, line 160 is 0, and all 1,000 of
    eligible dividends are excessive (Part III.1 tax 200)."""
    e = engine(
        schedule53=Schedule53(Decimal(-90000), Decimal(5000), Decimal(0)),
        schedule3=dividends("1000"),
    )
    assert amount(e, "sch53.line_590") == Decimal(-23000)
    assert amount(e, "sch55.line_160") == Decimal(0)
    assert amount(e, "t2.line_710") == Decimal(200)


def test_income_under_the_business_limit_adds_nothing() -> None:
    e = engine(gifi__9999=Decimal(77440))
    assert amount(e, "sch53.line_150") == Decimal(0)
    assert amount(e, "sch53.line_590") == Decimal(5000)


def test_eligible_dividends_need_the_grip_answer() -> None:
    e = engine(schedule53=None, schedule3=dividends("1000"))
    assert e.evaluate("t2.line_710") == MissingInput(("schedule53",))
    assert e.evaluate("t2.balance") == MissingInput(("schedule53",))


def test_no_eligible_dividends_no_part_iii_1() -> None:
    e = engine(schedule53=None, schedule3=dividends("0", paid="1000"))
    assert amount(e, "t2.line_710") == Decimal(0)
    assert amount(engine(schedule53=None), "t2.line_710") == Decimal(0)


def test_a_loss_carried_back_is_unsupported() -> None:
    losses = Schedule4((), None, (Decimal(1000), Decimal(0), Decimal(0)))
    value = engine(gifi__9999=Decimal(-5000), schedule4=losses).evaluate("sch53.line_590")
    assert isinstance(value, Unsupported)
    assert "Part 2" in value.reason


def _above_limit(tmp_path: Path, section: str = "") -> Path:
    example = ROOT / "examples" / "above-limit"
    for name in ("return.toml", "trial-balance.csv"):
        shutil.copy(example / name, tmp_path / name)
    with (tmp_path / "return.toml").open("a", encoding="utf-8") as f:
        f.write(section)
    return tmp_path


def test_a_notice_when_grip_changes_without_the_answer(tmp_path: Path) -> None:
    """The above-limit example has 78,800 taxed at the general rate."""
    folder = _above_limit(tmp_path)
    prepared = prepare(folder / "return.toml", folder / "trial-balance.csv")
    assert any("78,800.00" in n and "[schedule53]" in n for n in prepared.notices)


def test_grip_on_the_worksheet_end_to_end(tmp_path: Path) -> None:
    """With [schedule53] answered (no GRIP last year), GRIP at the end of the year is 72% of
    78,800 = 56,736, and the notice goes away."""
    section = (
        "\n[schedule53]\ngrip_end_of_previous_year = 0.00\n"
        "eligible_dividends_paid_previous_year = 0.00\n"
        "excessive_designations_previous_year = 0.00\n"
    )
    folder = _above_limit(tmp_path, section)
    prepared = prepare(folder / "return.toml", folder / "trial-balance.csv")
    assert prepared.missing_inputs == ()
    assert prepared.notices == ()
    values = {t.rule: t.value for t in prepared.trace}
    assert values["sch53.line_590"] == Decimal(56736)
    assert values["t2.balance"] == Decimal("11276.00")
    labels = [line.label for line in prepared.t2]
    assert labels.index("Sch. 53, 590") < labels.index("710")


@pytest.mark.parametrize(
    ("section", "message"),
    [
        (
            "grip_end_of_previous_year = 0.00\neligible_dividends_paid_previous_year = 100.00\n"
            "excessive_designations_previous_year = 200.00\n",
            "can't be more than",
        ),
        (
            "grip_end_of_previous_year = 0.00\neligible_dividends_paid_previous_year = -1.00\n"
            "excessive_designations_previous_year = 0.00\n",
            "must not be negative",
        ),
    ],
)
def test_schedule53_input_checks(tmp_path: Path, section: str, message: str) -> None:
    folder = _above_limit(tmp_path, "\n[schedule53]\n" + section)
    with pytest.raises(InputError) as caught:
        read_return(folder / "return.toml")
    assert any(message in item for item in caught.value.problems)
