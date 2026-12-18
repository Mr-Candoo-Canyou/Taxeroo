# SPDX-License-Identifier: GPL-3.0-or-later
"""The calculation engine: named, cited rules over dated parameters, with a trace.

Design: ``docs/MVP.md``, section 3. In short:

- Every T2 or schedule line is a :class:`Rule` with a name (``t2.line_430``), a formula, at
  least one :class:`Citation`, and the tax years it applies to. A rule whose formula was
  worked out from a description rather than read from the CRA's own calculation is marked
  ``basis="inferred"`` (``docs/research/t2-lines.md``).
- A rule's value is an amount (:class:`~decimal.Decimal`), :class:`NotApplicable`,
  :class:`MissingInput` or :class:`Unsupported`. The engine never turns the last three into
  zero by itself.
- Rates and limits come from the dated parameter files in ``data/``. When a value changes
  during the tax year, :meth:`Context.prorated` splits by days, as the CRA requires.
- Every evaluated rule leaves a :class:`TraceEntry`: its value, the rules, inputs and
  parameters it used, and its sources. Renderers read the trace, never the rules.

Rounding is deliberately absent: rules work in exact decimals, and form maps round.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Literal, NoReturn

from taxeroo.data_files import Parameter

# --- Values -----------------------------------------------------------------


@dataclass(frozen=True)
class NotApplicable:
    """The line doesn't apply to this return (for example, its schedule isn't needed)."""

    reason: str


@dataclass(frozen=True)
class MissingInput:
    """The line can't be calculated until the user supplies these inputs."""

    inputs: tuple[str, ...]


@dataclass(frozen=True)
class Unsupported:
    """The return needs something Taxeroo can't calculate yet (outside the MVP profile)."""

    reason: str


Value = Decimal | NotApplicable | MissingInput | Unsupported


class _Stop(Exception):  # control flow, not an error
    """Ends a formula early with a non-amount value."""

    def __init__(self, value: NotApplicable | MissingInput | Unsupported) -> None:
        super().__init__(value)
        self.value = value


class EngineError(Exception):
    """A defect in the rules or data, not in the user's return: no rule version for the
    tax year, a dependency cycle, a missing parameter, or a parameter with no value for
    the tax year."""


# --- Rules ------------------------------------------------------------------


@dataclass(frozen=True)
class Citation:
    """Where a rule comes from: document, edition, the part of it, a URL and, ideally, a quote."""

    document: str
    edition: str
    locator: str
    url: str
    quote: str = ""

    def __post_init__(self) -> None:
        if not self.url.startswith("https://"):
            raise ValueError(f"citation URL must be https://: {self.url!r}")
        if not (self.document.strip() and self.edition.strip() and self.locator.strip()):
            raise ValueError("a citation needs a document, an edition and a locator")


@dataclass(frozen=True)
class TaxYears:
    """The tax years a rule version applies to, by the date the tax year ends (inclusive)."""

    ending_from: dt.date | None = None
    ending_to: dt.date | None = None

    def covers(self, year_end: dt.date) -> bool:
        return (self.ending_from is None or year_end >= self.ending_from) and (
            self.ending_to is None or year_end <= self.ending_to
        )

    def overlaps(self, other: TaxYears) -> bool:
        lo = max(self.ending_from or dt.date.min, other.ending_from or dt.date.min)
        hi = min(self.ending_to or dt.date.max, other.ending_to or dt.date.max)
        return lo <= hi


Formula = Callable[["Context"], Decimal]


@dataclass(frozen=True)
class Rule:
    name: str
    description: str
    formula: Formula
    sources: tuple[Citation, ...]
    years: TaxYears = TaxYears()
    basis: Literal["stated", "inferred"] = "stated"
    note: str = ""

    def __post_init__(self) -> None:
        if not self.sources:
            raise ValueError(f"rule {self.name} has no citation (NIGHTLY.md, Rules)")
        if self.basis == "inferred" and not self.note.strip():
            raise ValueError(f"rule {self.name} is inferred: explain how in `note`")


class RuleSet:
    """All versions of all rules. Versions of one rule must not overlap in tax years."""

    def __init__(self) -> None:
        self._rules: dict[str, list[Rule]] = {}

    def add(self, rule: Rule) -> Rule:
        versions = self._rules.setdefault(rule.name, [])
        for other in versions:
            if other.years.overlaps(rule.years):
                raise ValueError(f"rule {rule.name}: two versions cover the same tax years")
        versions.append(rule)
        return rule

    def rule(
        self,
        name: str,
        description: str,
        *,
        sources: Iterable[Citation],
        years: TaxYears = TaxYears(),
        basis: Literal["stated", "inferred"] = "stated",
        note: str = "",
    ) -> Callable[[Formula], Formula]:
        """Decorator form of :meth:`add`."""

        def register(formula: Formula) -> Formula:
            self.add(Rule(name, description, formula, tuple(sources), years, basis, note))
            return formula

        return register

    def names(self) -> list[str]:
        return sorted(self._rules)

    def for_year(self, name: str, year_end: dt.date) -> Rule:
        versions = self._rules.get(name)
        if not versions:
            raise EngineError(f"no rule named {name}")
        for rule in versions:
            if rule.years.covers(year_end):
                return rule
        raise EngineError(f"rule {name} has no version for a tax year ending {year_end}")


# --- Tax years --------------------------------------------------------------


@dataclass(frozen=True)
class TaxYear:
    start: dt.date
    end: dt.date

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError("a tax year can't end before it starts")

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1


def shorter_than_51_weeks(year: TaxYear) -> bool:
    """The business limit's short-year test (T4012 (2025), ch. 4, line 410): prorate "if
    your tax year is shorter than 51 weeks". 51 weeks is 357 days."""
    return year.days < 51 * 7


def less_than_12_months(year: TaxYear) -> bool:
    """CCA's short-year test (Income Tax Regulations 1100(3), read in summary only; see
    docs/research/t2-lines.md, section 8): "Where a taxation year is less than 12 months".
    A 12-month year ends the day before the same calendar date a year later."""
    try:
        anniversary = year.start.replace(year=year.start.year + 1)
    except ValueError:  # starts on February 29
        anniversary = dt.date(year.start.year + 1, 3, 1)
    return year.end < anniversary - dt.timedelta(days=1)


# --- Evaluation -------------------------------------------------------------


@dataclass(frozen=True)
class ParameterSegment:
    """One value of a parameter and the days of the tax year it was in effect."""

    start: dt.date
    end: dt.date
    value: Decimal
    source: str

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1


@dataclass(frozen=True)
class ParameterUse:
    key: str
    segments: tuple[ParameterSegment, ...]


@dataclass(frozen=True)
class TraceEntry:
    rule: str
    description: str
    value: Value
    basis: str
    note: str
    sources: tuple[Citation, ...]
    rules_used: tuple[tuple[str, Value], ...]
    inputs_used: tuple[tuple[str, object], ...]
    parameters_used: tuple[ParameterUse, ...]


@dataclass
class _Usage:
    rules: dict[str, Value] = field(default_factory=dict)
    inputs: dict[str, object] = field(default_factory=dict)
    parameters: dict[str, ParameterUse] = field(default_factory=dict)


class Context:
    """What a formula can see. Every lookup is recorded in the trace."""

    def __init__(self, engine: Engine, usage: _Usage) -> None:
        self._engine = engine
        self._usage = usage

    @property
    def tax_year(self) -> TaxYear:
        return self._engine.tax_year

    def amount(self, rule: str) -> Decimal:
        """Another line's amount. If it is not applicable or missing input, so is this one."""
        value = self._engine.evaluate(rule)
        self._usage.rules[rule] = value
        if isinstance(value, Decimal):
            return value
        raise _Stop(value)

    def amounts(self, *rules: str) -> list[Decimal]:
        """Several lines' amounts. All are evaluated before stopping, so a missing input
        anywhere is reported together with the others: unsupported wins, then missing input
        (every missing fact listed), then not applicable."""
        values = []
        for rule in rules:
            value = self._engine.evaluate(rule)
            self._usage.rules[rule] = value
            values.append(value)
        unsupported = [v for v in values if isinstance(v, Unsupported)]
        if unsupported:
            raise _Stop(unsupported[0])
        if any(isinstance(v, MissingInput) for v in values):
            raise _Stop(MissingInput(()))  # evaluate() merges the inputs missing below
        not_applicable = [v for v in values if isinstance(v, NotApplicable)]
        if not_applicable:
            raise _Stop(not_applicable[0])
        return [v for v in values if isinstance(v, Decimal)]

    def amount_or_zero(self, rule: str) -> Decimal:
        """Another line's amount, counting "not applicable" as nil. Missing input and
        unsupported still stop."""
        value = self._engine.evaluate(rule)
        self._usage.rules[rule] = value
        if isinstance(value, Decimal):
            return value
        if isinstance(value, NotApplicable):
            return Decimal(0)
        raise _Stop(value)

    def input(self, key: str) -> object:
        """A fact from the return. Missing facts make this line :class:`MissingInput`."""
        if key not in self._engine.facts:
            raise _Stop(MissingInput((key,)))
        value = self._engine.facts[key]
        self._usage.inputs[key] = value
        return value

    def not_applicable(self, reason: str) -> NoReturn:
        """End this formula: the line doesn't apply."""
        raise _Stop(NotApplicable(reason))

    def unsupported(self, reason: str) -> NoReturn:
        """End this formula: the return needs something Taxeroo can't calculate yet."""
        raise _Stop(Unsupported(reason))

    def has_input(self, key: str) -> bool:
        """Whether the return supplies a fact, without making it a dependency."""
        return key in self._engine.facts

    def parameter(self, key: str) -> Decimal:
        """A parameter's value for the tax year. Fails if it changes during the year: use
        :meth:`prorated` for those."""
        use = self._parameter_use(key)
        if len(use.segments) != 1:
            raise EngineError(
                f"{key} changes during the tax year; the rule must use prorated(), not parameter()"
            )
        return use.segments[0].value

    def prorated(self, key: str, base: Decimal) -> Decimal:
        """``base`` times the parameter, split by the days each value was in effect.

        CRA, Corporation tax rates: "If the rate changes during the tax year, you have to
        base your calculation on the number of days in the year that each rate is in effect."
        """
        use = self._parameter_use(key)
        days = Decimal(self.tax_year.days)
        return sum((base * s.value * Decimal(s.days) / days for s in use.segments), Decimal(0))

    def _parameter_use(self, key: str) -> ParameterUse:
        use = self._engine.parameter_segments(key)
        self._usage.parameters[key] = use
        return use


class Engine:
    """Evaluates rules for one return. Results and the trace are cached per rule."""

    def __init__(
        self,
        rules: RuleSet,
        tax_year: TaxYear,
        facts: Mapping[str, object],
        parameters: Mapping[str, Parameter],
    ) -> None:
        self.rules = rules
        self.tax_year = tax_year
        self.facts = facts
        self.parameters = parameters
        self._results: dict[str, Value] = {}
        self._trace: dict[str, TraceEntry] = {}
        self._in_progress: list[str] = []

    def evaluate(self, name: str) -> Value:
        if name in self._results:
            return self._results[name]
        if name in self._in_progress:
            cycle = " -> ".join([*self._in_progress[self._in_progress.index(name) :], name])
            raise EngineError(f"dependency cycle: {cycle}")
        rule = self.rules.for_year(name, self.tax_year.end)

        self._in_progress.append(name)
        usage = _Usage()
        try:
            value: Value = rule.formula(Context(self, usage))
            if not isinstance(value, Decimal):
                raise EngineError(f"rule {name} returned {type(value).__name__}, not Decimal")
        except _Stop as stop:
            value = stop.value
            if isinstance(value, MissingInput):
                value = MissingInput(_missing_inputs(value, usage))
        finally:
            self._in_progress.pop()

        self._results[name] = value
        self._trace[name] = TraceEntry(
            rule=name,
            description=rule.description,
            value=value,
            basis=rule.basis,
            note=rule.note,
            sources=rule.sources,
            rules_used=tuple(usage.rules.items()),
            inputs_used=tuple(usage.inputs.items()),
            parameters_used=tuple(usage.parameters.values()),
        )
        return value

    def trace(self) -> list[TraceEntry]:
        """Every rule evaluated so far, in the order they finished."""
        return list(self._trace.values())

    def parameter_segments(self, key: str) -> ParameterUse:
        """The values of a parameter in force during the tax year, with their days."""
        param = self.parameters.get(key)
        if param is None:
            raise EngineError(f"no parameter {key} in data/")
        first = param.values[0]
        if self.tax_year.start < first.effective:
            known = "" if first.effective_known else " (earliest date confirmed by a source)"
            raise EngineError(
                f"{key} has no value before {first.effective}{known}; "
                f"the tax year starts {self.tax_year.start}"
            )
        segments = []
        for i, entry in enumerate(param.values):
            next_start = param.values[i + 1].effective if i + 1 < len(param.values) else None
            seg_start = max(entry.effective, self.tax_year.start)
            seg_end = self.tax_year.end
            if next_start is not None:
                seg_end = min(seg_end, next_start - dt.timedelta(days=1))
            if seg_start <= seg_end:
                segments.append(ParameterSegment(seg_start, seg_end, entry.value, entry.source))
        return ParameterUse(key, tuple(segments))


def _missing_inputs(value: MissingInput, usage: _Usage) -> tuple[str, ...]:
    """The inputs missing for this rule, including those missing for the rules it used."""
    missing = list(value.inputs)
    for used in usage.rules.values():
        if isinstance(used, MissingInput):
            missing.extend(used.inputs)
    return tuple(dict.fromkeys(missing))
