# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare a return end to end: read the inputs, build the GIFI statements, evaluate every
T2 line, and collect what the outputs need. Nothing here formats anything.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from taxeroo import dates, gifi_statements
from taxeroo.data_files import Parameter, load_all
from taxeroo.engine import Engine, MissingInput, TraceEntry, Value
from taxeroo.gifi import check as gifi_check
from taxeroo.inputs import (
    InputError,
    ReturnFile,
    read_opening_balances,
    read_return,
    read_trial_balance,
    scope_problems,
)
from taxeroo.t2 import grip, jurisdictions, rdtoh, schedule2, schedule8, schedule50
from taxeroo.t2.facts import build_facts
from taxeroo.t2.rules import ruleset
from taxeroo.t2.schedule4 import YearRow, by_year_of_origin
from taxeroo.t2.schedule8 import ClassResult

#: Worksheet order: (rule, line label). Descriptions come from the rules themselves.
T2_LINES: tuple[tuple[str, str], ...] = (
    ("t2.line_300", "300"),
    ("t2.line_311", "311"),
    ("t2.line_331", "331"),
    ("t2.line_360", "360"),
    ("sch7.line_032", "Sch. 7, 032"),
    ("sch7.line_092", "Sch. 7, 092"),
    ("sch7.amount_w", "Sch. 7, W"),
    ("sch7.line_745", "Sch. 7, 745"),
    ("t2.line_400", "400"),
    ("t2.line_405", "405"),
    ("t2.line_410", "410"),
    ("t2.line_422", "422"),
    ("t2.line_426", "426"),
    ("t2.business_limit_assigned", "—"),
    ("t2.line_428", "428"),
    ("t2.sbd_base", "—"),
    ("t2.line_430", "430"),
    ("t2.line_440", "440"),
    ("t2.line_450", "450"),
    ("t2.line_550", "550"),
    ("t2.line_604", "604"),
    ("t2.line_608", "608"),
    ("t2.line_638", "638"),
    ("t2.line_700", "700"),
    ("t2.line_710", "710"),
    # The province's or territory's own lines go here (jurisdictions.lines).
    ("t2.line_760", "760"),
    ("t2.line_770", "770"),
    ("t2.line_784", "784"),
    ("t2.line_840", "840"),
    ("t2.line_890", "890"),
    ("t2.balance", "—"),
)
SCHEDULE8_LINES: tuple[tuple[str, str], ...] = (
    ("sch8.cca", "21"),
    ("sch8.recapture", "19"),
    ("sch8.terminal_loss", "20"),
)
SCHEDULE4_LINES: tuple[tuple[str, str], ...] = (
    ("sch4.amount_1m", "1M"),
    ("sch4.line_100", "100"),
    ("sch4.line_102", "102"),
    ("sch4.line_110", "110"),
    ("sch4.line_130", "130"),
    ("sch4.line_901", "901"),
    ("sch4.line_902", "902"),
    ("sch4.line_903", "903"),
    ("sch4.amount_1r", "1R"),
    ("sch4.line_180", "180"),
)
SCHEDULE2_LINES: tuple[tuple[str, str], ...] = (
    ("sch2.amount_1a", "1A"),
    ("sch2.line_239", "239"),
    ("sch2.line_240", "240"),
    ("sch2.line_210", "210"),
    ("sch2.amount_1d", "1D"),
    ("sch2.amount_2a", "2A"),
    ("sch2.amount_2h", "2H"),
    ("sch2.line_260", "260"),
    ("sch2.line_280", "280"),
)
SCHEDULE1_LINES: tuple[tuple[str, str], ...] = (
    ("sch1.amount_a", "A"),
    ("sch1.line_101", "101"),
    ("sch1.line_102", "102"),
    ("sch1.line_104", "104"),
    ("sch1.line_106", "106"),
    ("sch1.line_107", "107"),
    ("sch1.line_112", "112"),
    ("sch1.line_120", "120"),
    ("sch1.line_121", "121"),
    ("sch1.line_199", "199"),
    ("sch1.line_500", "500"),
    ("sch1.amount_b", "B"),
    ("sch1.line_403", "403"),
    ("sch1.line_404", "404"),
    ("sch1.line_499", "499"),
    ("sch1.line_510", "510"),
    ("sch1.amount_c", "C"),
)

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


@dataclass(frozen=True)
class Line:
    label: str
    entry: TraceEntry


@dataclass(frozen=True)
class Prepared:
    ret: ReturnFile
    statements: gifi_statements.GifiStatements
    gifi_findings: tuple[str, ...]
    schedule8: tuple[Line, ...]
    schedule8_classes: tuple[ClassResult, ...]
    schedule1: tuple[Line, ...]
    schedule2: tuple[Line, ...]
    schedule2_years: tuple[YearRow, ...]
    schedule4: tuple[Line, ...]
    schedule4_years: tuple[YearRow, ...]
    t2: tuple[Line, ...]
    schedule50: schedule50.Schedule50
    #: Schedule 101, the opening balance sheet, for a first return (None otherwise, or when
    #: ``opening-balances.csv`` is missing, which ``missing_inputs`` then says).
    schedule101: gifi_statements.GifiStatements | None
    schedule101_findings: tuple[str, ...]
    scope_problems: tuple[str, ...]
    missing_inputs: tuple[str, ...]
    trace: tuple[TraceEntry, ...]
    filing_due: dt.date
    balance_due: dt.date
    balance_due_three_months: dt.date
    #: Things the user must know that no line shows, such as a refund Taxeroo can't
    #: calculate yet.
    notices: tuple[str, ...] = ()


def prepare(
    return_file: Path,
    trial_balance_file: Path,
    *,
    opening_balances_file: Path | None = None,
    extra_facts: Mapping[str, object] | None = None,
    parameters: Mapping[str, Parameter] | None = None,
) -> Prepared:
    """Run a return. Raises the input readers' errors for invalid files and
    :class:`~taxeroo.gifi_statements.UnsupportedItems` for books Taxeroo can't use yet;
    everything else (missing answers, out-of-scope lines) is reported in the result."""
    ret = read_return(return_file)
    statements = gifi_statements.build(read_trial_balance(trial_balance_file))
    findings = tuple(f"{f.message} ({f.source})" for f in gifi_check(statements.amounts))
    opening, opening_findings = _schedule101(ret, statements, opening_balances_file)
    facts = build_facts(ret, statements, extra_facts)
    engine = Engine(
        ruleset(), ret.tax_year, facts, parameters if parameters is not None else load_all(DATA_DIR)
    )

    def lines(spec: tuple[tuple[str, str], ...]) -> tuple[Line, ...]:
        for rule, _ in spec:
            engine.evaluate(rule)
        by_rule = {t.rule: t for t in engine.trace()}
        return tuple(Line(label, by_rule[rule]) for rule, label in spec)

    sch8 = lines(SCHEDULE8_LINES)
    classes: tuple[ClassResult, ...] = ()
    if ret.schedule8 is not None and isinstance(engine.evaluate("sch8.cca"), Decimal):
        rates = {
            n: engine.parameter_segments(f"ca/cca_rate_class_{n}").segments[0].value
            for n in schedule8.SUPPORTED_CLASSES
        }
        classes = schedule8.compute_all(ret.schedule8, rates, ret.tax_year)
    sch1 = lines(SCHEDULE1_LINES)
    sch2 = lines(SCHEDULE2_LINES)
    gifts: tuple[YearRow, ...] = ()
    claimed = engine.evaluate("sch2.line_260")
    if ret.schedule2 is not None and isinstance(claimed, Decimal):
        gifts = schedule2.by_year_of_origin(ret.schedule2, ret.tax_year, claimed)
    sch4 = lines(SCHEDULE4_LINES)
    years: tuple[YearRow, ...] = ()
    applied = engine.evaluate("sch4.line_130")
    current = engine.evaluate("sch4.line_110")
    back = engine.evaluate("sch4.amount_1r")
    if (
        ret.schedule4 is not None
        and isinstance(applied, Decimal)
        and isinstance(current, Decimal)
        and isinstance(back, Decimal)
    ):
        years = by_year_of_origin(ret.schedule4, ret.tax_year, applied, current, back)
    t2 = lines(
        _t2_lines(
            ret.corporation.jurisdiction,
            with_rdtoh=ret.schedule3 is not None,
            with_grip=ret.schedule53 is not None,
        )
    )
    every = (*sch8, *sch1, *sch2, *sch4, *t2)
    missing = sorted({key for line in every for key in _missing(line.entry.value)})
    if ret.status.first_return and opening is None:
        missing.append(OPENING_BALANCES)
    end = ret.tax_year.end
    return Prepared(
        ret=ret,
        statements=statements,
        gifi_findings=findings,
        schedule8=sch8,
        schedule8_classes=classes,
        schedule1=sch1,
        schedule2=sch2,
        schedule2_years=gifts,
        schedule4=sch4,
        schedule4_years=years,
        t2=t2,
        schedule50=schedule50.build(ret),
        schedule101=opening,
        schedule101_findings=opening_findings,
        scope_problems=tuple(scope_problems(ret)),
        missing_inputs=tuple(missing),
        trace=tuple(engine.trace()),
        filing_due=dates.filing_due(end),
        balance_due=dates.balance_due(end),
        balance_due_three_months=dates.balance_due(end, three_months=True),
        notices=_notices(engine.evaluate("t2.line_450"), engine.evaluate("sch53.line_150"), ret),
    )


def _notices(line_450: Value, general_rate_income: Value, ret: ReturnFile) -> tuple[str, ...]:
    """What the worksheet must tell the user that no line shows (docs/research/
    investment-income.md, section 5)."""
    notices = []
    if isinstance(line_450, Decimal) and line_450 > 0 and ret.schedule3 is None:
        notices.append(
            f"Line 450, the refundable portion of Part I tax ({line_450:,.2f}), adds to the "
            "non-eligible refundable dividend tax on hand (NERDTOH, line 545), which is "
            "refunded at 38 1/3% of taxable dividends paid. Answer [schedule3] with last "
            "year's balances to have line 545 calculated for next year."
        )
    if (
        isinstance(general_rate_income, Decimal)
        and general_rate_income > 0
        and ret.schedule53 is None
    ):
        notices.append(
            f"The corporation has income taxed at the general rate ({general_rate_income:,.2f}), "
            "which adds 72% of it to its general rate income pool (GRIP). Schedule 53 is filed "
            "when the GRIP changes; answer [schedule53] with last year's GRIP to have it "
            "calculated."
        )
    return tuple(notices)


def _t2_lines(
    jurisdiction: str, *, with_rdtoh: bool, with_grip: bool
) -> tuple[tuple[str, str], ...]:
    """T2_LINES with the province's or territory's own lines before line 760, the general
    rate income pool before line 710 when the return answers [schedule53], and the
    refundable dividend tax on hand before line 784 when it answers [schedule3]."""
    at = T2_LINES.index(("t2.line_760", "760"))
    spec = T2_LINES[:at] + jurisdictions.lines(jurisdiction) + T2_LINES[at:]
    if with_grip:
        at = spec.index(("t2.line_710", "710"))
        spec = spec[:at] + grip.SCHEDULE53_LINES + grip.SCHEDULE55_LINES + spec[at:]
    if with_rdtoh:
        at = spec.index(("t2.line_784", "784"))
        spec = spec[:at] + rdtoh.LINES + spec[at:]
    return spec


OPENING_BALANCES = "opening-balances.csv (Schedule 101, the opening balance sheet)"


def _schedule101(
    ret: ReturnFile, closing: gifi_statements.GifiStatements, path: Path | None
) -> tuple[gifi_statements.GifiStatements | None, tuple[str, ...]]:
    """The opening balance sheet of a first return: "Schedule 101 shows the corporation's
    opening balance sheet information for the first return of a new corporation" (RC4088)."""
    if path is None:
        return None, ()
    if not ret.status.first_return:
        raise InputError(
            path,
            [
                "opening balances (Schedule 101) are only for a first return; status.first_return "
                "is false"
            ],
        )
    opening = gifi_statements.build(read_opening_balances(path))
    findings = [f"{f.message} ({f.source})" for f in gifi_check(opening.amounts)]
    start = opening.amounts.get("3849", 0)
    carried = closing.amounts.get("3660", 0)
    if start != carried:
        findings.append(
            f"Schedule 101 retained earnings (3849) are {start:,} but Schedule 100's retained "
            f"earnings at the start of the year (3660) are {carried:,}; for a first return "
            "they should normally agree (inferred)"
        )
    return opening, tuple(findings)


def _missing(value: Value) -> tuple[str, ...]:
    return value.inputs if isinstance(value, MissingInput) else ()
