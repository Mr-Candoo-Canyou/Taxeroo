# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the calculation engine core, with fictional rules and parameters."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest

from taxeroo.data_files import DatedValue, Parameter
from taxeroo.engine import (
    Citation,
    Context,
    Engine,
    EngineError,
    MissingInput,
    NotApplicable,
    Rule,
    RuleSet,
    TaxYear,
    TaxYears,
    less_than_12_months,
    shorter_than_51_weeks,
)

CITE = Citation("Test document", "Rev. 1", "section 1", "https://example.org/doc", "quote")
CALENDAR_2026 = TaxYear(dt.date(2026, 1, 1), dt.date(2026, 12, 31))


def param(key: str, *values: tuple[dt.date, str], known: bool = True) -> Parameter:
    jurisdiction, name = key.split("/")
    return Parameter(
        jurisdiction,
        name,
        "test parameter",
        "fraction",
        tuple(
            DatedValue(day, Decimal(v), "https://example.org/rate", "q", day, known)
            for day, v in values
        ),
    )


def make_rules() -> RuleSet:
    rules = RuleSet()

    @rules.rule("t.income", "Income", sources=[CITE])
    def income(ctx: Context) -> Decimal:
        value = ctx.input("income")
        assert isinstance(value, Decimal)
        return value

    @rules.rule("t.donations", "Donations", sources=[CITE])
    def donations(ctx: Context) -> Decimal:
        ctx.not_applicable("no donations schedule in this profile")

    @rules.rule("t.taxable", "Taxable income", sources=[CITE])
    def taxable(ctx: Context) -> Decimal:
        return max(ctx.amount("t.income") - ctx.amount_or_zero("t.donations"), Decimal(0))

    @rules.rule("t.strict", "Uses donations strictly", sources=[CITE])
    def strict(ctx: Context) -> Decimal:
        return ctx.amount("t.donations")

    @rules.rule("t.tax", "Tax", sources=[CITE])
    def tax(ctx: Context) -> Decimal:
        return ctx.prorated("ca-nu/test_rate", ctx.amount("t.taxable"))

    @rules.rule("t.flat_rate", "Flat rate", sources=[CITE])
    def flat_rate(ctx: Context) -> Decimal:
        return ctx.parameter("ca-nu/test_rate")

    return rules


RATE_2019_CHANGE = param(
    "ca-nu/test_rate", (dt.date(2010, 1, 1), "0.04"), (dt.date(2019, 7, 1), "0.03")
)


def engine(
    facts: dict[str, object] | None = None,
    year: TaxYear = CALENDAR_2026,
    rules: RuleSet | None = None,
    parameters: tuple[Parameter, ...] = (RATE_2019_CHANGE,),
) -> Engine:
    return Engine(
        rules or make_rules(),
        year,
        {"income": Decimal("100000")} if facts is None else facts,
        {f"{p.jurisdiction}/{p.name}": p for p in parameters},
    )


def test_rules_compute_through_dependencies() -> None:
    e = engine()
    assert e.evaluate("t.taxable") == Decimal(100000)
    assert e.evaluate("t.tax") == Decimal(3000)


def test_not_applicable_is_a_state_not_zero() -> None:
    e = engine()
    assert e.evaluate("t.donations") == NotApplicable("no donations schedule in this profile")
    # amount() propagates it; amount_or_zero() counts it as nil.
    assert isinstance(e.evaluate("t.strict"), NotApplicable)
    assert e.evaluate("t.taxable") == Decimal(100000)


def test_missing_input_propagates_with_the_input_named() -> None:
    e = engine(facts={})
    assert e.evaluate("t.tax") == MissingInput(("income",))
    entries = {t.rule: t for t in e.trace()}
    assert entries["t.taxable"].value == MissingInput(("income",))


def test_parameter_constant_during_year() -> None:
    assert engine().evaluate("t.flat_rate") == Decimal("0.03")


def test_parameter_that_changes_during_the_year_must_be_prorated() -> None:
    year_2019 = TaxYear(dt.date(2019, 1, 1), dt.date(2019, 12, 31))
    with pytest.raises(EngineError, match="prorated"):
        engine(year=year_2019).evaluate("t.flat_rate")
    # 181 days at 4% (Jan 1 to Jun 30) and 184 days at 3% (Jul 1 to Dec 31), of 365.
    expected = Decimal(100000) * (Decimal("0.04") * 181 + Decimal("0.03") * 184) / 365
    tax = engine(year=year_2019).evaluate("t.tax")
    assert isinstance(tax, Decimal)
    assert abs(tax - expected) < Decimal("1e-20")
    assert round(tax, 2) == Decimal("3495.89")


def test_proration_records_the_segments_in_the_trace() -> None:
    year = TaxYear(dt.date(2019, 4, 1), dt.date(2020, 3, 31))
    e = engine(year=year)
    e.evaluate("t.tax")
    (use,) = next(t for t in e.trace() if t.rule == "t.tax").parameters_used
    assert [(s.start, s.end, s.value, s.days) for s in use.segments] == [
        (dt.date(2019, 4, 1), dt.date(2019, 6, 30), Decimal("0.04"), 91),
        (dt.date(2019, 7, 1), dt.date(2020, 3, 31), Decimal("0.03"), 275),
    ]


def test_tax_year_before_the_first_known_value_is_refused() -> None:
    late = param("ca-nu/test_rate", (dt.date(2025, 1, 1), "0.03"), known=False)
    straddling = TaxYear(dt.date(2024, 7, 1), dt.date(2025, 6, 30))
    with pytest.raises(EngineError, match="earliest date confirmed"):
        engine(year=straddling, parameters=(late,)).evaluate("t.flat_rate")
    assert engine(parameters=(late,)).evaluate("t.flat_rate") == Decimal("0.03")


def test_missing_parameter_is_an_engine_error() -> None:
    with pytest.raises(EngineError, match="no parameter"):
        engine(parameters=()).evaluate("t.flat_rate")


def test_trace_records_rules_inputs_and_sources() -> None:
    e = engine()
    e.evaluate("t.tax")
    entries = {t.rule: t for t in e.trace()}
    assert list(entries) == ["t.income", "t.donations", "t.taxable", "t.tax"]
    assert entries["t.income"].inputs_used == (("income", Decimal(100000)),)
    assert dict(entries["t.taxable"].rules_used) == {
        "t.income": Decimal(100000),
        "t.donations": NotApplicable("no donations schedule in this profile"),
    }
    assert entries["t.tax"].sources == (CITE,)
    assert entries["t.tax"].basis == "stated"


def test_results_are_cached() -> None:
    calls = []
    rules = RuleSet()

    @rules.rule("t.a", "A", sources=[CITE])
    def a(ctx: Context) -> Decimal:
        calls.append(1)
        return Decimal(1)

    @rules.rule("t.b", "B", sources=[CITE])
    def b(ctx: Context) -> Decimal:
        return ctx.amount("t.a") + ctx.amount("t.a")

    e = engine(rules=rules)
    assert e.evaluate("t.b") == Decimal(2)
    assert e.evaluate("t.a") == Decimal(1)
    assert len(calls) == 1


def test_dependency_cycle_is_reported() -> None:
    rules = RuleSet()

    @rules.rule("t.a", "A", sources=[CITE])
    def a(ctx: Context) -> Decimal:
        return ctx.amount("t.b")

    @rules.rule("t.b", "B", sources=[CITE])
    def b(ctx: Context) -> Decimal:
        return ctx.amount("t.a")

    with pytest.raises(EngineError, match=r"t\.a -> t\.b -> t\.a"):
        engine(rules=rules).evaluate("t.a")


def test_rule_versions_are_chosen_by_tax_year_end() -> None:
    rules = RuleSet()
    old = TaxYears(ending_to=dt.date(2025, 12, 31))
    new = TaxYears(ending_from=dt.date(2026, 1, 1))
    rules.add(Rule("t.rate", "Rate", lambda ctx: Decimal("0.10"), (CITE,), old))
    rules.add(Rule("t.rate", "Rate", lambda ctx: Decimal("0.09"), (CITE,), new))
    assert engine(rules=rules).evaluate("t.rate") == Decimal("0.09")
    year_2025 = TaxYear(dt.date(2025, 1, 1), dt.date(2025, 12, 31))
    assert engine(rules=rules, year=year_2025).evaluate("t.rate") == Decimal("0.10")
    with pytest.raises(ValueError, match="same tax years"):
        rules.add(Rule("t.rate", "Rate", lambda ctx: Decimal(0), (CITE,), TaxYears()))


def test_no_version_for_the_year() -> None:
    rules = RuleSet()
    rules.add(Rule("t.x", "X", lambda ctx: Decimal(0), (CITE,), TaxYears(dt.date(2030, 1, 1))))
    with pytest.raises(EngineError, match="no version"):
        engine(rules=rules).evaluate("t.x")
    with pytest.raises(EngineError, match="no rule named"):
        engine(rules=rules).evaluate("t.y")


def test_every_rule_needs_a_citation_and_inferred_rules_need_a_note() -> None:
    with pytest.raises(ValueError, match="no citation"):
        Rule("t.x", "X", lambda ctx: Decimal(0), ())
    with pytest.raises(ValueError, match="inferred"):
        Rule("t.x", "X", lambda ctx: Decimal(0), (CITE,), basis="inferred")
    rule = Rule("t.x", "X", lambda ctx: Decimal(0), (CITE,), basis="inferred", note="why")
    assert rule.basis == "inferred"
    with pytest.raises(ValueError, match="https"):
        Citation("Doc", "Rev. 1", "s. 1", "http://example.org")


def test_formula_must_return_a_decimal() -> None:
    rules = RuleSet()
    rules.add(Rule("t.bad", "Bad", lambda ctx: 1, (CITE,)))  # type: ignore[arg-type, return-value]
    with pytest.raises(EngineError, match="not Decimal"):
        engine(rules=rules).evaluate("t.bad")


@pytest.mark.parametrize(
    ("start", "end", "days", "under_51_weeks", "under_12_months"),
    [
        ("2026-01-01", "2026-12-31", 365, False, False),
        ("2024-01-01", "2024-12-31", 366, False, False),
        ("2026-01-01", "2026-12-23", 357, False, True),  # exactly 51 weeks
        ("2026-01-01", "2026-12-22", 356, True, True),
        ("2026-01-01", "2026-12-30", 364, False, True),
        ("2026-03-01", "2027-02-28", 365, False, False),
        ("2024-02-29", "2025-02-28", 366, False, False),
        ("2024-02-29", "2025-02-27", 365, False, True),
        ("2026-01-01", "2027-01-07", 372, False, False),
    ],
)
def test_short_year_tests(
    start: str, end: str, days: int, under_51_weeks: bool, under_12_months: bool
) -> None:
    year = TaxYear(dt.date.fromisoformat(start), dt.date.fromisoformat(end))
    assert year.days == days
    assert shorter_than_51_weeks(year) is under_51_weeks
    assert less_than_12_months(year) is under_12_months


def test_tax_year_cannot_end_before_it_starts() -> None:
    with pytest.raises(ValueError, match="end before"):
        TaxYear(dt.date(2026, 1, 2), dt.date(2026, 1, 1))


def test_unsupported_propagates_even_through_amount_or_zero() -> None:
    from taxeroo.engine import Unsupported

    rules = RuleSet()

    @rules.rule("t.investment", "Investment income", sources=[CITE])
    def investment(ctx: Context) -> Decimal:
        ctx.unsupported("investment income needs Schedule 7 Part 1")

    @rules.rule("t.total", "Total", sources=[CITE])
    def total(ctx: Context) -> Decimal:
        return ctx.amount_or_zero("t.investment") + Decimal(1)

    @rules.rule("t.has", "Has input", sources=[CITE])
    def has(ctx: Context) -> Decimal:
        return Decimal(1) if ctx.has_input("income") else Decimal(0)

    e = engine(rules=rules)
    assert e.evaluate("t.total") == Unsupported("investment income needs Schedule 7 Part 1")
    assert e.evaluate("t.has") == Decimal(1)
    assert engine(rules=rules, facts={}).evaluate("t.has") == Decimal(0)


def test_amounts_reports_every_missing_input_together() -> None:
    rules = RuleSet()
    for key in ("x", "y"):
        rules.add(Rule(f"t.{key}", key, lambda ctx, k=key: ctx.input(k), (CITE,)))  # type: ignore[misc]
    rules.add(Rule("t.sum", "Sum", lambda ctx: sum(ctx.amounts("t.x", "t.y"), Decimal(0)), (CITE,)))
    assert engine(rules=rules, facts={}).evaluate("t.sum") == MissingInput(("x", "y"))
    both: dict[str, object] = {"x": Decimal(1), "y": Decimal(2)}
    assert engine(rules=rules, facts=both).evaluate("t.sum") == Decimal(3)
