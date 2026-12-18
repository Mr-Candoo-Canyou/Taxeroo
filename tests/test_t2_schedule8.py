# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for Schedule 8 (capital cost allowance), mostly with worked figures from the CRA
and the Department of Finance."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from pathlib import Path

import pytest

from taxeroo.data_files import load_all
from taxeroo.engine import Engine, TaxYear, Unsupported
from taxeroo.inputs import Addition, CcaClass, Disposition, InputError, read_return
from taxeroo.t2.rules import ruleset
from taxeroo.t2.schedule8 import compute_class, incentive_kind

D = Decimal
EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "nunavut-services"
PARAMETERS = load_all(Path(__file__).resolve().parent.parent / "data")
CALENDAR_2026 = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 12, 31))


def add(cost: str, day: str, eligible: bool = True, available: str | None = None) -> Addition:
    acquired = dt.date.fromisoformat(day)
    return Addition(
        "item (fictional)", D(cost), acquired, dt.date.fromisoformat(available or day), eligible
    )


def cca_class(
    ucc: str,
    *additions: Addition,
    proceeds: str | None = None,
    remaining: bool = True,
    claim: str | None = None,
    number: str = "8",
) -> CcaClass:
    dispositions = (Disposition("sold (fictional)", D(proceeds)),) if proceeds else ()
    return CcaClass(number, D(ucc), additions, dispositions, remaining, D(claim) if claim else None)


def test_t4012_example_5_aiip_with_nil_factor_and_half_year_rule() -> None:
    """T4012 (2025), chapter 3, Example 5: tax year July 1, 2024 to June 30, 2025; opening UCC
    450,000; additions 200,000, of which 150,000 is AIIP; rate 30%. Column 17 = 25,000;
    column 21 = 187,500; column 22 = 462,500. AIIP available for use after 2023 has a nil
    factor, so column 15 is nil."""
    year = TaxYear(dt.date(2024, 7, 1), dt.date(2025, 6, 30))
    result = compute_class(
        cca_class("450000", add("150000", "2024-09-01"), add("50000", "2024-09-01", False)),
        D("0.30"),
        year,
    )
    c = result.columns
    assert (c["10"], c["15"], c["17"], c["21"], c["22"]) == (
        D(650000),
        D(0),
        D(25000),
        D(187500),
        D(462500),
    )


def test_t4012_example_6_riip_full_write_off() -> None:
    """T4012 (2025), chapter 3, Example 6: RIIP of 1,200,000 in a class with a factor of 1 and
    a 50% rate: column 16 = 1,200,000 and the "maximum CCA deduction of $1,200,000"."""
    result = compute_class(
        cca_class("0", add("1200000", "2025-05-01")),
        D("0.50"),
        TaxYear(dt.date(2025, 1, 1), dt.date(2025, 12, 31)),
        factor_for=lambda kind, available: D(1),
    )
    c = result.columns
    assert (c["5"], c["16"], c["21"], c["22"]) == (D(1200000), D(1200000), D(1200000), D(0))


def test_finance_2025_example_riip_class_10() -> None:
    """Finance explanatory notes (2025-11-25), Regulation 1100(2), Example 1: a $100 Class 10
    RIIP available in 2025 gets $45 of first-year CCA, against $15 under the half-year rule."""
    year = TaxYear(dt.date(2025, 1, 1), dt.date(2025, 12, 31))
    riip = compute_class(cca_class("0", add("100", "2025-03-01")), D("0.30"), year)
    plain = compute_class(cca_class("0", add("100", "2025-03-01", False)), D("0.30"), year)
    assert riip.columns["21"] == D(45)
    assert plain.columns["21"] == D(15)


def test_cra_aii_page_example_6_aiip_available_in_2024() -> None:
    """CRA, Accelerated investment incentive, Example 6: Class 10 property available in 2024
    gets $90 of first-year CCA against $45 under the normal rules (here, $300 of cost)."""
    year = TaxYear(dt.date(2024, 1, 1), dt.date(2024, 12, 31))
    aiip = compute_class(cca_class("0", add("300", "2024-03-01")), D("0.30"), year)
    plain = compute_class(cca_class("0", add("300", "2024-03-01", False)), D("0.30"), year)
    assert aiip.columns["21"] == D(90)
    assert plain.columns["21"] == D(45)


def test_short_year_prorates_the_maximum() -> None:
    year = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 6, 30))  # 181 days
    result = compute_class(cca_class("36000"), D("0.20"), year)
    assert result.columns["21"] == D(7200) * 181 / 365


def test_recapture_and_terminal_loss() -> None:
    recapture = compute_class(cca_class("1000", proceeds="3000"), D("0.20"), CALENDAR_2026)
    assert (recapture.columns["19"], recapture.columns["21"]) == (D(2000), D(0))
    loss = compute_class(
        cca_class("5000", proceeds="1000", remaining=False), D("0.20"), CALENDAR_2026
    )
    assert (loss.columns["20"], loss.columns["21"], loss.columns["22"]) == (D(4000), D(0), D(0))


def test_dispositions_reduce_the_half_year_adjustment() -> None:
    """Column 17 = 0.5 x (column 3 - 4 - 5 - 9), not below zero."""
    result = compute_class(
        cca_class("10000", add("4000", "2026-02-01", False), proceeds="1000"),
        D("0.20"),
        CALENDAR_2026,
    )
    assert result.columns["17"] == D(1500)
    assert result.columns["21"] == (D(13000) - D(1500)) * D("0.20")


def test_lower_claim() -> None:
    result = compute_class(cca_class("36000", claim="1000"), D("0.20"), CALENDAR_2026)
    assert (result.columns["21"], result.columns["22"]) == (D(1000), D(35000))


@pytest.mark.parametrize(
    ("acquired", "available", "kind"),
    [
        ("2018-11-20", "2019-01-01", "other"),
        ("2018-11-21", "2018-11-21", "aiip"),
        ("2024-12-31", "2027-12-31", "aiip"),
        ("2024-12-31", "2028-01-01", "other"),
        ("2025-01-01", "2025-01-01", "riip"),
        ("2026-06-01", "2033-12-31", "riip"),
        ("2026-06-01", "2034-01-01", "other"),
    ],
)
def test_incentive_dates(acquired: str, available: str, kind: str) -> None:
    a, b = dt.date.fromisoformat(acquired), dt.date.fromisoformat(available)
    assert incentive_kind(a, b, True) == kind
    assert incentive_kind(a, b, False) == "other"


def engine(classes: tuple[CcaClass, ...], year: TaxYear = CALENDAR_2026) -> Engine:
    return Engine(ruleset(), year, {"schedule8.classes": classes}, PARAMETERS)  # Schedule 8 only


def test_rules_total_the_classes() -> None:
    e = engine(
        (
            cca_class("36000"),
            cca_class("1000", proceeds="3000", number="10"),
        )
    )
    assert e.evaluate("sch8.cca") == D(7200)
    assert e.evaluate("sch8.recapture") == D(2000)
    assert e.evaluate("sch8.terminal_loss") == D(0)


@pytest.mark.parametrize(
    ("classes", "reason"),
    [
        ((cca_class("1000", number="50"),), "class 50"),
        ((cca_class("0", add("500", "2026-02-01"), proceeds="600"),), "netting"),
        ((cca_class("1000", claim="999999"),), "more than the maximum"),
    ],
)
def test_unsupported_cases(classes: tuple[CcaClass, ...], reason: str) -> None:
    value = engine(classes).evaluate("sch8.cca")
    assert isinstance(value, Unsupported)
    assert reason in value.reason


def test_no_depreciable_property_is_nil() -> None:
    assert engine(()).evaluate("sch8.cca") == D(0)


def test_example_return_class_8() -> None:
    ret = read_return(EXAMPLE / "return.toml")
    assert ret.schedule8 is not None
    assert engine(ret.schedule8).evaluate("sch8.cca") == D(7200)


RETURN = (EXAMPLE / "return.toml").read_text(encoding="utf-8")
CLASS_8 = "property_remaining = true\n"


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        (
            '\n[[schedule8.classes.additions]]\ndescription = "Desk"\ncost = 500\n'
            "acquired = 2025-06-01\navailable_for_use = 2025-06-01\n"
            "incentive_conditions_met = true\n",
            "must be in the tax year",
        ),
        (
            '\n[[schedule8.classes.additions]]\ndescription = "Desk"\ncost = 500\n'
            "acquired = 2026-06-01\navailable_for_use = 2026-06-01\n",
            "missing 'incentive_conditions_met'",
        ),
        (
            '\n[[schedule8.classes.dispositions]]\ndescription = "Old desk"\nproceeds = -5\n',
            "zero or more",
        ),
        (
            '\n[[schedule8.classes]]\nclass = "8"\nopening_ucc = 0\nproperty_remaining = true\n',
            "appears twice",
        ),
    ],
)
def test_schedule8_input_checks(tmp_path: Path, extra: str, message: str) -> None:
    assert CLASS_8 in RETURN
    path = tmp_path / "return.toml"
    path.write_text(RETURN.replace(CLASS_8, CLASS_8 + extra, 1), encoding="utf-8")
    with pytest.raises(InputError) as e:
        read_return(path)
    assert any(message in p for p in e.value.problems), e.value.problems


def nal(cost: str, acquired: str, seller_since: str) -> Addition:
    day = dt.date.fromisoformat(acquired)
    return Addition(
        "bought from a related company (fictional)",
        D(cost),
        day,
        day,
        False,
        from_non_arms_length=True,
        seller_owned_since=dt.date.fromisoformat(seller_since),
    )


@pytest.mark.parametrize(
    ("seller_since", "exempt"),
    [
        # Regulations 1100(2.2)(f): owned "from a day that was at least 364 days before the
        # end of the taxation year": 2026-12-31 minus 364 days is 2026-01-01.
        ("2026-01-01", True),
        ("2026-01-02", False),
        ("2020-05-01", True),
        ("2026-03-01", False),
    ],
)
def test_non_arms_length_half_year_exemption(seller_since: str, exempt: bool) -> None:
    result = compute_class(
        cca_class("10000", nal("4000", "2026-06-01", seller_since)), D("0.20"), CALENDAR_2026
    )
    assert result.columns["17"] == (D(0) if exempt else D(2000))
    assert result.columns["21"] == (D(2800) if exempt else D(2400))


def test_arms_length_purchase_is_never_exempt() -> None:
    plain = Addition("desk (fictional)", D(4000), dt.date(2026, 6, 1), dt.date(2026, 6, 1), False)
    result = compute_class(cca_class("10000", plain), D("0.20"), CALENDAR_2026)
    assert result.columns["17"] == D(2000)


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ("from_non_arms_length = true\n", "seller_owned_since is required"),
        ("seller_owned_since = 2020-01-01\n", "only with from_non_arms_length"),
    ],
)
def test_non_arms_length_input_checks(tmp_path: Path, fields: str, message: str) -> None:
    extra = (
        '\n[[schedule8.classes.additions]]\ndescription = "Press"\ncost = 500\n'
        "acquired = 2026-06-01\navailable_for_use = 2026-06-01\n"
        f"incentive_conditions_met = false\n{fields}"
    )
    path = tmp_path / "return.toml"
    path.write_text(RETURN.replace(CLASS_8, CLASS_8 + extra, 1), encoding="utf-8")
    with pytest.raises(InputError) as e:
        read_return(path)
    assert any(message in p for p in e.value.problems), e.value.problems


def test_t4012_example_4_aiip_declining_balance() -> None:
    """T4012 (2025), chapter 3, Example 4: UCC 45,000 plus 20,000 of AIIP (column 12) gives
    column 10 = 65,000 and CCA (column 21) = 20% x 65,000 = 13,000, with no half-year
    adjustment. The guide prints column 22 as 52,200, but its formula (column 10 minus
    column 21) gives 52,000: a misprint (docs/research/t2-lines.md, open item 9)."""
    year = TaxYear(dt.date(2025, 1, 1), dt.date(2025, 12, 31))
    aiip = add("20000", "2024-06-01", True, "2025-02-01")
    c = compute_class(cca_class("45000", aiip), D("0.20"), year).columns
    assert (c["4"], c["10"], c["17"], c["21"], c["22"]) == (
        D(20000),
        D(65000),
        D(0),
        D(13000),
        D(52000),
    )
