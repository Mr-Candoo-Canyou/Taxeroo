# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for Canadian interest as aggregate investment income: Schedule 7 Parts 1, 2 and 6,
and T2 lines 400, 440, 450, 604, 638 and 700. Fictional figures, worked by hand in
docs/research/investment-income.md, section 7.

The main case is the nunavut-services example (77,440 of active business income) plus
10,000 of bank interest, calendar 2026."""

from __future__ import annotations

import datetime as dt
import shutil
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.data_files import load_all
from taxeroo.engine import Engine, MissingInput, TaxYear, Unsupported
from taxeroo.inputs import Schedule2, Schedule4
from taxeroo.prepare import prepare
from taxeroo.render import to_json, worksheet_html
from taxeroo.t2.rules import ruleset

ROOT = Path(__file__).resolve().parent.parent
PARAMETERS = load_all(ROOT / "data")
RULES = ruleset()
CALENDAR_2026 = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 12, 31))
TINY = Decimal("1e-18")
TEN_TWO_THIRDS = Decimal(32) / 300
THIRTY_TWO_THIRDS = Decimal(92) / 300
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
    "gifi.2599": Decimal(250000),
    "gifi.8299": Decimal(400000),
}


def engine(net_income: str, interest: str, **changes: object) -> Engine:
    facts = {
        **BASE,
        "gifi.9999": Decimal(net_income),
        "gifi.8094": Decimal(interest),
        **{k.replace("__", "."): v for k, v in changes.items()},
    }
    return Engine(RULES, CALENDAR_2026, facts, PARAMETERS)


def amount(e: Engine, rule: str) -> Decimal:
    value = e.evaluate(rule)
    assert isinstance(value, Decimal), (rule, value)
    return value


def close(value: Decimal, expected: Decimal) -> bool:
    return abs(value - expected) < TINY


def test_rates_are_the_cra_fractions() -> None:
    assert close(
        PARAMETERS["ca/refundable_tax_on_investment_income_rate"].values[-1].value,
        TEN_TWO_THIRDS,
    )
    assert close(PARAMETERS["ca/refundable_portion_rate"].values[-1].value, THIRTY_TWO_THIRDS)


def test_the_hand_worked_case() -> None:
    """77,440 of business income and 10,000 of interest: line 604 = 10 2/3% × 10,000 =
    1,066.67; line 700 = 9% × 77,440 + 38 2/3% × 10,000 = 10,836.27; line 450 = 30 2/3% ×
    10,000 = 3,066.67; Nunavut 3% × 77,440 + 12% × 10,000 = 3,523.20."""
    e = engine("87440", "10000")
    expected = {
        "t2.line_300": "87440",
        "sch7.line_032": "10000",
        "sch7.line_092": "10000",
        "sch7.amount_w": "10000",
        "sch7.line_745": "10000",
        "t2.line_400": "77440",
        "t2.line_360": "87440",
        "t2.line_405": "87440",
        "t2.sbd_base": "77440",
        "t2.line_430": "14713.60",
        "t2.line_440": "10000",
        "t2.line_550": "33227.20",
        "t2.line_608": "8744.00",
        "t2.line_638": "0",
        "nu.lower_rate_income": "77440",
        "nu.higher_rate_income": "10000",
        "t2.line_760": "3523.20",
    }
    assert {k: amount(e, k) for k in expected} == {k: Decimal(v) for k, v in expected.items()}
    assert close(amount(e, "t2.line_604"), Decimal(10000) * TEN_TWO_THIRDS)
    assert round(amount(e, "t2.line_604"), 2) == Decimal("1066.67")
    assert round(amount(e, "t2.line_700"), 2) == Decimal("10836.27")
    assert close(amount(e, "t2.line_450"), Decimal(10000) * THIRTY_TWO_THIRDS)
    assert round(amount(e, "t2.line_450"), 2) == Decimal("3066.67")


def test_related_expenses_reduce_income_from_property() -> None:
    """10,000 of interest and 1,000 of interest paid on money borrowed to invest: line 032
    is 9,000, and line 400 keeps the 77,440 of business income."""
    e = engine("86440", "10000", schedule7__related_expenses=Decimal(1000))
    assert amount(e, "sch7.line_032") == Decimal(9000)
    assert amount(e, "t2.line_400") == Decimal(77440)
    assert amount(e, "t2.line_440") == Decimal(9000)
    assert close(amount(e, "t2.line_604"), Decimal(9000) * TEN_TWO_THIRDS)


def test_interest_needs_the_related_expenses_answer() -> None:
    facts = {**BASE, "gifi.9999": Decimal(87440), "gifi.8094": Decimal(10000)}
    del facts["schedule7.related_expenses"]
    e = Engine(RULES, CALENDAR_2026, facts, PARAMETERS)
    assert e.evaluate("t2.line_440") == MissingInput(("schedule7.related_expenses",))


def test_no_interest_needs_no_answer() -> None:
    facts = {**BASE, "gifi.9999": Decimal(77440)}
    del facts["schedule7.related_expenses"]
    e = Engine(RULES, CALENDAR_2026, facts, PARAMETERS)
    for rule in ("t2.line_440", "t2.line_450", "t2.line_604"):
        assert amount(e, rule) == Decimal(0)
    assert amount(e, "t2.line_700") == Decimal("6969.60")


def test_expenses_above_the_interest_are_unsupported() -> None:
    e = engine("76440", "1000", schedule7__related_expenses=Decimal(2000))
    value = e.evaluate("t2.line_440")
    assert isinstance(value, Unsupported)
    assert "loss from property" in value.reason


def test_a_business_loss_with_interest() -> None:
    """A business loss of 6,000 and 10,000 of interest: line 300 = 4,000, line 400 = 0
    (not negative), line 604 = 10 2/3% × 4,000 = 426.67, line 700 = 1,520 + 426.67 − 400 =
    1,546.67, and line 450 = 30 2/3% × 4,000 = 1,226.67 (amount L)."""
    e = engine("4000", "10000")
    assert amount(e, "t2.line_400") == Decimal(0)
    assert amount(e, "t2.line_440") == Decimal(10000)
    assert amount(e, "t2.sbd_base") == Decimal(0)
    assert close(amount(e, "t2.line_604"), Decimal(4000) * TEN_TWO_THIRDS)
    assert round(amount(e, "t2.line_700"), 2) == Decimal("1546.67")
    assert close(amount(e, "t2.line_450"), Decimal(4000) * THIRTY_TWO_THIRDS)


def test_only_a_ccpc_pays_the_refundable_tax() -> None:
    e = engine("87440", "10000", status__ccpc_throughout_year=False)
    assert isinstance(e.evaluate("t2.line_604"), Unsupported)
    assert isinstance(e.evaluate("t2.line_450"), Unsupported)


@pytest.mark.parametrize("business", ["0.01", "77440", "500000", "800000.50"])
@pytest.mark.parametrize("interest", ["0.01", "10000", "75000"])
def test_net_federal_rates(business: str, interest: str) -> None:
    """9% on income eligible for the SBD, 15% on other business income and 38 2/3%
    (38% − 10% + 10 2/3%) on investment income, of which 30 2/3% is refundable."""
    b, i = Decimal(business), Decimal(interest)
    e = engine(str(b + i), interest)
    eligible = min(b, Decimal(500000))
    expected = (
        Decimal("0.09") * eligible
        + Decimal("0.15") * (b - eligible)
        + (Decimal("0.28") + TEN_TWO_THIRDS) * i
    )
    assert abs(amount(e, "t2.line_700") - expected) < Decimal("1e-15")
    assert abs(amount(e, "t2.line_450") - THIRTY_TWO_THIRDS * i) < Decimal("1e-15")


def test_provinces_tax_interest_at_the_full_rate() -> None:
    """Interest isn't in the SBD amount: the Northwest Territories tax it at 11.5% and
    Ontario at 11.5% with no small business deduction."""
    nt = engine("87440", "10000", corporation__jurisdiction="NT")
    assert amount(nt, "t2.line_760") == Decimal("1548.80") + Decimal("1150.000")
    on = engine("87440", "10000", corporation__jurisdiction="ON")
    assert amount(on, "on.amount_2h") == Decimal(77440)
    rate_2026 = (Decimal("0.083") * 181 + Decimal("0.093") * 184) / 365
    assert close(amount(on, "on.tax"), Decimal("10055.60") - Decimal(77440) * rate_2026)
    assert round(amount(on, "t2.line_760"), 2) == Decimal("3237.70")


def _example_with_interest(tmp_path: Path, schedule7: bool = True, dividends: bool = False) -> Path:
    example = ROOT / "examples" / "nunavut-services"
    for name in ("return.toml", "trial-balance.csv"):
        shutil.copy(example / name, tmp_path / name)
    rows = ["1050,Savings account,1002,10000.00", "4100,Interest on savings,8094,-10000.00"]
    if dividends:
        rows += ["3200,Dividends declared,3700,5000.00", "1060,Dividend paid,1002,-5000.00"]
    with (tmp_path / "trial-balance.csv").open("a", encoding="utf-8") as f:
        f.write("\n".join(rows) + "\n")
    if schedule7:
        with (tmp_path / "return.toml").open("a", encoding="utf-8") as f:
            f.write("\n[schedule7]\nrelated_expenses = 0.00\n")
    return tmp_path


def test_a_return_with_interest_end_to_end(tmp_path: Path) -> None:
    """The nunavut-services example with 10,000 of bank interest: line 700 = 6,969.60 +
    3,866.67 = 10,836.27, Nunavut 3,523.20, balance owing 10,836.27 + 3,523.20 − 6,000 =
    8,359.47."""
    folder = _example_with_interest(tmp_path)
    prepared = prepare(folder / "return.toml", folder / "trial-balance.csv")
    assert prepared.scope_problems == ()
    assert prepared.missing_inputs == ()
    assert prepared.gifi_findings == ()
    values = {t.rule: t.value for t in prepared.trace}
    assert values["t2.line_440"] == Decimal(10000)
    for rule, expected in (
        ("t2.line_700", "10836.27"),
        ("t2.line_760", "3523.20"),
        ("t2.balance", "8359.47"),
    ):
        value = values[rule]
        assert isinstance(value, Decimal)
        assert round(value, 2) == Decimal(expected), rule
    labels = [line.label for line in prepared.t2]
    for label in ("Sch. 7, 032", "Sch. 7, 745", "440", "450", "604"):
        assert label in labels
    assert len(prepared.notices) == 1
    assert "NERDTOH" in prepared.notices[0]
    assert "3,066.67" in prepared.notices[0]
    assert "refundable portion of Part I tax" in worksheet_html(prepared)
    assert to_json(prepared)["notices"] == list(prepared.notices)


def test_interest_without_the_answer_is_missing_input(tmp_path: Path) -> None:
    folder = _example_with_interest(tmp_path, schedule7=False)
    prepared = prepare(folder / "return.toml", folder / "trial-balance.csv")
    assert "schedule7.related_expenses" in prepared.missing_inputs


def test_dividends_declared_need_the_schedule3_answer(tmp_path: Path) -> None:
    """With dividends declared in the books, the dividend refund needs [schedule3]."""
    folder = _example_with_interest(tmp_path, dividends=True)
    prepared = prepare(folder / "return.toml", folder / "trial-balance.csv")
    assert "schedule3" in prepared.missing_inputs


def test_the_examples_have_no_notices() -> None:
    example = ROOT / "examples" / "nunavut-services"
    prepared = prepare(example / "return.toml", example / "trial-balance.csv")
    assert prepared.notices == ()
