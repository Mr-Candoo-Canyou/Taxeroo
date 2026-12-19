# SPDX-License-Identifier: GPL-3.0-or-later
"""Outputs (docs/MVP.md, section 5): a JSON file of every computed line with its trace, and
a printable HTML review worksheet. Renderers read the prepared return and its trace, never
the rules.

Amounts in JSON are exact decimal strings. The worksheet shows them to the cent: no CRA
rule for rounding T2 lines was found (docs/research/t2-lines.md, section 1), and GIFI
amounts are already whole dollars.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from jinja2 import Environment, PackageLoader, select_autoescape

from taxeroo import __version__
from taxeroo.engine import (
    Citation,
    MissingInput,
    NotApplicable,
    ParameterUse,
    TraceEntry,
    Unsupported,
    Value,
)
from taxeroo.prepare import Line, Prepared
from taxeroo.t2.schedule4 import YearRow

JSON_FORMAT = "taxeroo-results/1"


def value_state(value: Value) -> tuple[str, str]:
    """(state, text): the state is amount, not_applicable, missing_input or unsupported."""
    if isinstance(value, Decimal):
        return "amount", exact(value)
    if isinstance(value, NotApplicable):
        return "not_applicable", value.reason
    if isinstance(value, MissingInput):
        return "missing_input", ", ".join(value.inputs)
    if isinstance(value, Unsupported):
        return "unsupported", value.reason
    raise TypeError(value)


def exact(value: Decimal) -> str:
    """The exact value in plain notation, without trailing zeros: 3292.80000 → 3292.8."""
    text = f"{value.normalize():f}"
    return "0" if text == "-0" else text


def money(value: Decimal) -> str:
    """Dollars and cents with thousands separators, for display only."""
    return f"{value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):,}"


def _year_row(y: YearRow, fmt: Callable[[Decimal], str]) -> dict[str, str]:
    """One row of a balance-by-year-of-origin table (Schedules 2 and 4, Part 6)."""
    return {
        "year_end": y.year_end.isoformat(),
        "opening": fmt(y.opening),
        "expired": fmt(y.expired),
        "applied": fmt(y.applied),
        "closing": fmt(y.closing),
    }


def _opening_json(prepared: Prepared) -> dict[str, Any] | None:
    """Schedule 101 for a first return: balance sheet items only."""
    opening = prepared.schedule101
    if opening is None:
        return None
    return {
        "amounts": opening.schedule("100"),
        "rounding_adjustments": [
            {"code": a.code, "exact": exact(a.exact), "rounded": a.rounded, "adjusted": a.adjusted}
            for a in opening.adjustments
        ],
        "findings": list(prepared.schedule101_findings),
    }


def _citation(c: Citation) -> dict[str, str]:
    return {
        "document": c.document,
        "edition": c.edition,
        "locator": c.locator,
        "url": c.url,
        "quote": c.quote,
    }


def _parameter(use: ParameterUse) -> dict[str, Any]:
    return {
        "key": use.key,
        "segments": [
            {
                "from": s.start.isoformat(),
                "to": s.end.isoformat(),
                "days": s.days,
                "value": exact(s.value),
                "source": s.source,
            }
            for s in use.segments
        ],
    }


def _entry(entry: TraceEntry) -> dict[str, Any]:
    state, text = value_state(entry.value)
    return {
        "description": entry.description,
        "state": state,
        "value": text if state == "amount" else None,
        "detail": None if state == "amount" else text,
        "basis": entry.basis,
        "note": entry.note,
        "sources": [_citation(c) for c in entry.sources],
        "rules_used": {r: value_state(v)[1] for r, v in entry.rules_used},
        "inputs_used": {k: str(v) for k, v in entry.inputs_used},
        "parameters_used": [_parameter(p) for p in entry.parameters_used],
    }


def to_json(prepared: Prepared) -> dict[str, Any]:
    ret = prepared.ret
    statements = prepared.statements
    return {
        "format": JSON_FORMAT,
        "taxeroo_version": __version__,
        "notice": "Working paper: not a CRA form. Do not file.",
        "corporation": {
            "name": ret.corporation.name,
            "business_number": ret.corporation.business_number,
            "jurisdiction": ret.corporation.jurisdiction,
        },
        "tax_year": {
            "start": ret.tax_year.start.isoformat(),
            "end": ret.tax_year.end.isoformat(),
            "days": ret.tax_year.days,
        },
        "scope_problems": list(prepared.scope_problems),
        "missing_inputs": list(prepared.missing_inputs),
        "notices": list(prepared.notices),
        "lines": {
            "schedule8": {line.entry.rule: {"column": line.label} for line in prepared.schedule8},
            "schedule1": {line.entry.rule: {"line": line.label} for line in prepared.schedule1},
            "schedule2": {line.entry.rule: {"line": line.label} for line in prepared.schedule2},
            "schedule4": {line.entry.rule: {"line": line.label} for line in prepared.schedule4},
            "t2": {line.entry.rule: {"line": line.label} for line in prepared.t2},
        },
        "trace": {entry.rule: _entry(entry) for entry in prepared.trace},
        "gifi": {
            "amounts": statements.amounts,
            "rounding_adjustments": [
                {
                    "code": a.code,
                    "exact": exact(a.exact),
                    "rounded": a.rounded,
                    "adjusted": a.adjusted,
                }
                for a in statements.adjustments
            ],
            "findings": list(prepared.gifi_findings),
        },
        "gifi_opening": _opening_json(prepared),
        "schedule2_by_year_of_origin": [_year_row(y, exact) for y in prepared.schedule2_years],
        "schedule4_by_year_of_origin": [_year_row(y, exact) for y in prepared.schedule4_years],
        "schedule8_classes": [
            {
                "class": c.number,
                "columns": {k: exact(v) for k, v in c.columns.items()},
                "note": c.note,
            }
            for c in prepared.schedule8_classes
        ],
        "schedule50": {
            "rows": [row.lines for row in prepared.schedule50.rows],
            "warnings": list(prepared.schedule50.warnings),
        },
        "schedule141": ret.schedule141.lines() if ret.schedule141 else None,
        "due_dates": {
            "filing": prepared.filing_due.isoformat(),
            "balance_two_months": prepared.balance_due.isoformat(),
            "balance_three_months": prepared.balance_due_three_months.isoformat(),
        },
    }


_ENV = Environment(
    loader=PackageLoader("taxeroo", "templates"),
    autoescape=select_autoescape(["html"]),
    trim_blocks=True,
    lstrip_blocks=True,
)


def line_view(line: Line) -> dict[str, Any]:
    """One worksheet row: the line's amount or state, how it was calculated, its sources."""
    state, text = value_state(line.entry.value)
    return {
        "label": line.label,
        "rule": line.entry.rule,
        "description": line.entry.description,
        "state": state,
        "display": money(Decimal(text)) if state == "amount" else text,
        "basis": line.entry.basis,
        "note": line.entry.note,
        "sources": line.entry.sources,
        "uses": [(r, _display(v)) for r, v in line.entry.rules_used],
        "inputs": [(k, str(v)) for k, v in line.entry.inputs_used],
        "parameters": line.entry.parameters_used,
    }


def worksheet_html(prepared: Prepared, generated: dt.date | None = None) -> str:
    """The printable review worksheet."""
    template = _ENV.get_template("worksheet.html")

    view = line_view

    statements = prepared.statements
    gifi_rows = [
        {
            "code": code,
            "name": statements.table[code].name,
            "schedule": statements.table[code].schedule,
            "amount": f"{amount:,}",
        }
        for code, amount in statements.amounts.items()
    ]
    opening = prepared.schedule101
    opening_rows: list[dict[str, str]] = []
    if opening is not None:
        opening_rows = [
            {"code": code, "name": opening.table[code].name, "amount": f"{amount:,}"}
            for code, amount in opening.schedule("100").items()
        ]
    return template.render(
        p=prepared,
        opening_rows=opening_rows,
        ret=prepared.ret,
        schedule8=[view(line) for line in prepared.schedule8],
        schedule8_classes=[
            {
                "number": c.number,
                "note": c.note,
                "cols": {
                    k: (f"{v * 100:.0f}%" if k == "18" else money(v)) for k, v in c.columns.items()
                },
            }
            for c in prepared.schedule8_classes
        ],
        schedule1=[view(line) for line in prepared.schedule1],
        schedule2=[view(line) for line in prepared.schedule2],
        schedule2_years=[_year_row(y, money) for y in prepared.schedule2_years],
        schedule4=[view(line) for line in prepared.schedule4],
        schedule4_years=[_year_row(y, money) for y in prepared.schedule4_years],
        t2=[view(line) for line in prepared.t2],
        gifi_rows=gifi_rows,
        totals={t.code: t for t in statements.totals},
        schedule141=prepared.ret.schedule141.lines() if prepared.ret.schedule141 else None,
        generated=(generated or dt.datetime.now(dt.UTC).date()).isoformat(),
        version=__version__,
    )


def _display(value: Value) -> str:
    state, text = value_state(value)
    return money(Decimal(text)) if state == "amount" else f"{state.replace('_', ' ')}: {text}"
