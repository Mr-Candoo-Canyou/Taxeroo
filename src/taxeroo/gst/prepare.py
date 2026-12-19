# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare one GST/HST reporting period end to end: read ``gst-hst.toml``, evaluate every
line through the engine, check the tax collected against revenue by rate, and render the
worksheet and JSON. Research: docs/research/gst-hst.md."""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from taxeroo import __version__
from taxeroo.data_files import Parameter, load_all
from taxeroo.dates import add_months
from taxeroo.engine import Engine, EngineError, MissingInput, TraceEntry
from taxeroo.gst.inputs import (
    FREQUENCIES,
    RATE_KEYS,
    GstReturn,
    read_gst_return,
    scope_problems,
)
from taxeroo.gst.rules import ruleset
from taxeroo.prepare import DATA_DIR, Line
from taxeroo.render import _ENV, exact, line_view, money, value_state

#: Worksheet order: (rule, line label).
LINES: tuple[tuple[str, str], ...] = (
    ("gst.line_101", "101"),
    ("gst.line_103", "103"),
    ("gst.line_104", "104"),
    ("gst.line_105", "105"),
    ("gst.line_106", "106"),
    ("gst.line_107", "107"),
    ("gst.line_108", "108"),
    ("gst.line_109", "109"),
    ("gst.line_110", "110"),
    ("gst.line_111", "111"),
    ("gst.line_112", "112"),
    ("gst.line_113a", "113 A"),
    ("gst.line_205", "205"),
    ("gst.line_405", "405"),
    ("gst.line_113b", "113 B"),
    ("gst.line_113c", "113 C"),
    ("gst.line_114", "114"),
    ("gst.line_115", "115"),
)
REVENUE_LABELS = {
    "gst_5": "Taxable at GST 5%",
    "hst_13": "Taxable at HST 13%",
    "hst_14": "Taxable at HST 14%",
    "hst_15": "Taxable at HST 15%",
    "zero_rated": "Zero-rated",
    "exempt": "Exempt",
    "other": "Other revenue",
}
#: Where each HST rate's history is kept: the participating provinces.
HST_PROVINCES = ("on", "nb", "nl", "ns", "pe")


#: CRA, GST/HST reporting requirements and deadlines (modified 2026-05-13; docs/research/
#: scope.md, section 5): monthly and quarterly filers file and pay one month after the end of
#: the reporting period; most annual filers "3 months after your fiscal year-end".
DUE_MONTHS = {"monthly": 1, "quarterly": 1, "annual": 3}
DEADLINES_URL = (
    "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/gst-hst-businesses/"
    "file-gst-hst-return/reporting-requirements-deadlines.html"
)


@dataclass(frozen=True)
class PreparedGst:
    ret: GstReturn
    lines: tuple[Line, ...]
    expected_tax: Decimal
    scope_problems: tuple[str, ...]
    missing_inputs: tuple[str, ...]
    warnings: tuple[str, ...]
    trace: tuple[TraceEntry, ...]
    due: dt.date  # file and pay by; a weekend or holiday moves it to the next business day


def prepare_gst(path: Path, *, parameters: Mapping[str, Parameter] | None = None) -> PreparedGst:
    ret = read_gst_return(path)
    params = parameters if parameters is not None else load_all(DATA_DIR)
    facts: dict[str, object] = {f"revenue.{k}": v for k, v in ret.revenue.items()}
    facts |= {f"tax.{k}": v for k, v in ret.tax.items()}
    facts["registrant.province"] = ret.province
    if ret.quick is not None:
        facts["quick"] = ret.quick
    engine = Engine(ruleset(ret.method), ret.period, facts, params)
    for rule, _ in LINES:
        engine.evaluate(rule)
    by_rule = {t.rule: t for t in engine.trace()}
    lines = tuple(Line(label, by_rule[rule]) for rule, label in LINES)
    missing = sorted(
        {
            k
            for line in lines
            if isinstance(line.entry.value, MissingInput)
            for k in line.entry.value.inputs
        }
    )
    expected = sum((ret.revenue[k] * rate for k, rate in RATE_KEYS.items()), Decimal(0))
    return PreparedGst(
        ret,
        lines,
        expected,
        tuple(scope_problems(ret)),
        tuple(missing),
        tuple(_warnings(ret, expected, engine)),
        tuple(engine.trace()),
        add_months(ret.period.end, DUE_MONTHS[ret.frequency]),
    )


def _warnings(ret: GstReturn, expected: Decimal, engine: Engine) -> list[str]:
    """Checks a reviewer should see; none of them changes a line."""
    warnings = []
    collected = ret.tax["collected"]
    if abs(collected - expected) >= 1:
        warnings.append(
            f"The GST/HST collected or collectible ({money(collected)}) differs from the "
            f"tax on taxable revenue at the rates entered ({money(expected)}) by "
            f"{money(collected - expected)}. Rounding each invoice to the cent explains only a "
            "few cents; check the revenue split and the tax accounts (Taxeroo's check, not a "
            "CRA rule)."
        )
    assigned = _assigned_frequency(ret, engine)
    order = list(FREQUENCIES)
    if assigned and order.index(ret.frequency) > order.index(assigned):
        warnings.append(
            f"With {money(ret.previous_year_taxable_supplies or Decimal(0))} of taxable supplies "
            f"last fiscal year, the CRA assigns a {assigned} reporting period (RC4022), not "
            f"{ret.frequency}."
        )
    for key, rate in RATE_KEYS.items():
        if key == "gst_5" or ret.revenue[key] == 0:
            continue
        if not any(_rate_in_force(engine, f"ca-{p}/hst_rate", rate) for p in HST_PROVINCES):
            warnings.append(
                f"Revenue is entered at HST {rate * 100:.0f}%, but no province had that HST "
                f"rate during the period ({ret.period.start} to {ret.period.end})."
            )
    return warnings


def _assigned_frequency(ret: GstReturn, engine: Engine) -> str | None:
    """RC4022's assigned reporting period for last year's taxable supplies, if given."""
    supplies = ret.previous_year_taxable_supplies
    if supplies is None:
        return None
    try:
        annual = engine.parameter_segments("ca/gst_annual_filing_threshold").segments[-1].value
        monthly = engine.parameter_segments("ca/gst_monthly_filing_threshold").segments[-1].value
    except (EngineError, KeyError):
        return None
    if supplies > monthly:
        return "monthly"
    return "quarterly" if supplies > annual else "annual"


def _rate_in_force(engine: Engine, key: str, rate: Decimal) -> bool:
    try:
        segments = engine.parameter_segments(key).segments
    except (EngineError, KeyError, ValueError):
        return False
    return any(s.value == rate for s in segments)


def to_json(prepared: PreparedGst) -> dict[str, Any]:
    ret = prepared.ret
    return {
        "format": "taxeroo-gst-hst/1",
        "taxeroo_version": __version__,
        "registrant": {"name": ret.name, "account": ret.account, "province": ret.province},
        "period": {
            "start": ret.period.start.isoformat(),
            "end": ret.period.end.isoformat(),
            "method": ret.method,
            "frequency": ret.frequency,
        },
        "due": prepared.due.isoformat(),
        "scope_problems": list(prepared.scope_problems),
        "missing_inputs": list(prepared.missing_inputs),
        "warnings": list(prepared.warnings),
        "expected_tax": exact(prepared.expected_tax),
        "lines": {
            line.label: {
                "rule": line.entry.rule,
                "state": value_state(line.entry.value)[0],
                "value": value_state(line.entry.value)[1],
            }
            for line in prepared.lines
        },
    }


def worksheet_html(prepared: PreparedGst, generated: dt.date | None = None) -> str:
    ret = prepared.ret
    revenue = [
        {
            "label": label,
            "amount": money(ret.revenue[key]),
            "tax": money(ret.revenue[key] * RATE_KEYS[key]) if key in RATE_KEYS else "—",
        }
        for key, label in REVENUE_LABELS.items()
    ]
    return _ENV.get_template("gst_worksheet.html").render(
        p=prepared,
        ret=ret,
        revenue=revenue,
        expected=money(prepared.expected_tax),
        lines=[line_view(line) for line in prepared.lines],
        generated=(generated or dt.datetime.now(dt.UTC).date()).isoformat(),
        version=__version__,
        deadlines=DEADLINES_URL,
    )
