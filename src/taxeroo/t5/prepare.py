# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare the T5 slips and T5 Summary for dividends paid in one calendar year: read
``t5.toml``, evaluate every box through the engine and render the worksheet and JSON.
Research: docs/research/t5.md."""

from __future__ import annotations

import calendar
import datetime as dt
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from taxeroo import __version__
from taxeroo.data_files import Parameter, load_all
from taxeroo.engine import Engine, TaxYear, TraceEntry
from taxeroo.prepare import DATA_DIR, Line
from taxeroo.render import _ENV, line_view, money, value_state
from taxeroo.t5.inputs import RECIPIENT_TYPES, Slip, T5Return, read_t5, scope_problems
from taxeroo.t5.rules import T4015_URL, ruleset

BOXES = ("10", "11", "12", "24", "25", "26")
#: T4015, chapter 4, "When do you not have to prepare a T5 slip": "amounts paid to one
#: recipient when the total amount for the year is less than $50."
SLIP_THRESHOLD = Decimal(50)
#: T4015, chapter 3, "Filing methods": "You must file information returns by Internet if you
#: file more than 5 information returns (slips) for a calendar year."
PAPER_LIMIT = 5


@dataclass(frozen=True)
class PreparedSlip:
    slip: Slip
    boxes: tuple[Line, ...]  # BOXES, in order


@dataclass(frozen=True)
class PreparedT5:
    ret: T5Return
    slips: tuple[PreparedSlip, ...]
    summary: tuple[Line, ...]  # lines 10, 11, 12, 24, 25, 26 and 31
    scope_problems: tuple[str, ...]
    warnings: tuple[str, ...]
    trace: tuple[TraceEntry, ...]
    due: dt.date  # the last day of February after the calendar year
    on_time_by: dt.date  # the next weekday when ``due`` falls on a weekend


def due_date(year: int) -> dt.date:
    """T4015, chapter 1, "Due date": "by the last day of February following the calendar year
    to which the information return applies"."""
    return dt.date(year + 1, 2, calendar.monthrange(year + 1, 2)[1])


def next_weekday(day: dt.date) -> dt.date:
    """T4015, chapter 1, "Due date": when a due date falls on a Saturday, Sunday or public
    holiday recognized by the CRA, the return "is considered on time if we receive it or if it
    is postmarked on or before the next business day". Public holidays aren't checked."""
    while day.weekday() >= 5:
        day += dt.timedelta(days=1)
    return day


def prepare_t5(path: Path, *, parameters: Mapping[str, Parameter] | None = None) -> PreparedT5:
    ret = read_t5(path)
    params = parameters if parameters is not None else load_all(DATA_DIR)
    facts: dict[str, object] = {"slips.count": Decimal(len(ret.slips))}
    for s in ret.slips:
        facts[f"slip_{s.number}.recipient_type"] = s.recipient_type
        facts[f"slip_{s.number}.other_dividends"] = s.other_dividends
        facts[f"slip_{s.number}.eligible_dividends"] = s.eligible_dividends
    year = TaxYear(dt.date(ret.year, 1, 1), dt.date(ret.year, 12, 31))
    engine = Engine(ruleset(len(ret.slips)), year, facts, params)
    slips = []
    for s in ret.slips:
        boxes = []
        for box in BOXES:
            rule = f"t5.slip_{s.number}.box_{box}"
            engine.evaluate(rule)
            boxes.append(rule)
        slips.append(boxes)
    summary_rules = [f"t5.line_{box}" for box in BOXES] + ["t5.line_31"]
    for rule in summary_rules:
        engine.evaluate(rule)
    by_rule = {t.rule: t for t in engine.trace()}
    due = due_date(ret.year)
    return PreparedT5(
        ret,
        tuple(
            PreparedSlip(
                s, tuple(Line(box, by_rule[rule]) for box, rule in zip(BOXES, rules, strict=True))
            )
            for s, rules in zip(ret.slips, slips, strict=True)
        ),
        tuple(Line(rule.removeprefix("t5.line_"), by_rule[rule]) for rule in summary_rules),
        tuple(scope_problems(ret)),
        tuple(_warnings(ret)),
        tuple(engine.trace()),
        due,
        next_weekday(due),
    )


def _warnings(ret: T5Return) -> list[str]:
    """Checks a reviewer should see; none of them changes a box."""
    warnings = []
    for s in ret.slips:
        total = s.other_dividends + s.eligible_dividends
        if total < SLIP_THRESHOLD:
            warnings.append(
                f"Slip {s.number} ({s.name}): {money(total)} for the year. The guide doesn't "
                'require a slip for "amounts paid to one recipient when the total amount for '
                'the year is less than $50" (T4015, chapter 4); count every amount paid to '
                "this recipient before leaving it out."
            )
    if len(ret.slips) > PAPER_LIMIT:
        warnings.append(
            f"{len(ret.slips)} slips: you must file by Internet when you file more than "
            f"{PAPER_LIMIT} slips for a calendar year (T4015, chapter 3)."
        )
    return warnings


def _line_json(line: Line) -> dict[str, str]:
    state, value = value_state(line.entry.value)
    return {"rule": line.entry.rule, "state": state, "value": value}


def to_json(prepared: PreparedT5) -> dict[str, Any]:
    ret = prepared.ret
    return {
        "format": "taxeroo-t5/1",
        "taxeroo_version": __version__,
        "payer": {"name": ret.payer, "account": ret.account},
        "year": ret.year,
        "due": prepared.due.isoformat(),
        "on_time_by": prepared.on_time_by.isoformat(),
        "scope_problems": list(prepared.scope_problems),
        "warnings": list(prepared.warnings),
        "slips": [
            {
                "number": p.slip.number,
                "recipient_type": p.slip.recipient_type,
                "name": p.slip.name,
                "second_name": p.slip.second_name,
                "boxes": {line.label: _line_json(line) for line in p.boxes},
            }
            for p in prepared.slips
        ],
        "summary": {line.label: _line_json(line) for line in prepared.summary},
    }


def _cell(line: Line) -> str:
    state, text = value_state(line.entry.value)
    if state == "amount":
        return money(Decimal(text))
    return "blank" if state == "not_applicable" else state.replace("_", " ")


def _summary_view(line: Line) -> dict[str, Any]:
    view = line_view(line)
    if line.label == "31" and isinstance(line.entry.value, Decimal):
        view["display"] = f"{line.entry.value:f}"  # a count, not dollars
    return view


def worksheet_html(prepared: PreparedT5, generated: dt.date | None = None) -> str:
    slips = [
        {
            "number": p.slip.number,
            "name": p.slip.name + (f" and {p.slip.second_name}" if p.slip.second_name else ""),
            "type": f"{p.slip.recipient_type} ({RECIPIENT_TYPES[p.slip.recipient_type]})",
            "cells": [_cell(line) for line in p.boxes],
            "lines": [line_view(line) for line in p.boxes],
        }
        for p in prepared.slips
    ]
    return _ENV.get_template("t5_worksheet.html").render(
        p=prepared,
        ret=prepared.ret,
        boxes=BOXES,
        slips=slips,
        summary=[_summary_view(line) for line in prepared.summary],
        generated=(generated or dt.datetime.now(dt.UTC).date()).isoformat(),
        version=__version__,
        guide=T4015_URL,
    )
