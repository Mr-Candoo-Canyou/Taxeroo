# SPDX-License-Identifier: GPL-3.0-or-later
"""The GST/HST quick method (RC4058, Quick Method of Accounting for GST/HST, Rev. 25):
lines 101, 103, 106 and 107 replace the regular method's. Research: docs/research/gst-hst.md,
section 3.

"To calculate the amount of GST/HST to remit, multiply the revenue from your supplies
(including the GST/HST) for the reporting period by the quick method remittance rate, or
rates, that apply to your situation." (RC4058)

Revenue including tax is worked out as revenue at each rate × (1 + the rate), since the input
gives revenue without tax by the rate charged (inferred; the books' actual tax can differ by
the cents of rounding each invoice). Not supported: supplies that aren't eligible (real
property, capital property and others RC4058 lists), the special rules for a business
starting or stopping the method mid-year, and public service bodies' special quick method.
"""

from __future__ import annotations

import csv
import tomllib
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from functools import cache
from pathlib import Path

from taxeroo.engine import Citation, Context, RuleSet
from taxeroo.gst.inputs import QUICK_TABLES_FROM, RATE_KEYS, QuickMethod

DATA = Path(__file__).resolve().parents[3] / "data" / "gst-quick"
_RC4058 = (
    "https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4058/"
    "quick-method-accounting-gst-hst.html"
)


def rc4058(locator: str, quote: str = "") -> Citation:
    return Citation(
        "RC4058 Quick Method of Accounting for GST/HST",
        "RC4058(E) Rev. 25, modified 2025-07-21",
        locator,
        _RC4058,
        quote,
    )


@dataclass(frozen=True)
class Cell:
    rate: Decimal
    credit: Decimal


@cache
def tables() -> tuple[dict[tuple[str, str, int], Cell], dict[str, int]]:
    """The remittance rates by (table, supply, column), and the column for each province."""
    with (DATA / "source.toml").open("rb") as f:
        source = tomllib.load(f)
    with (DATA / source["rates_file"]).open(encoding="utf-8", newline="") as f:
        cells = {
            (row["table"], row["supply"], int(row["column"])): Cell(
                Decimal(row["rate"]), Decimal(row["credit"])
            )
            for row in csv.DictReader(f)
        }
    return cells, {k: int(v) for k, v in source["columns"].items()}


def _quick(ctx: Context) -> QuickMethod:
    value = ctx.input("quick")
    if not isinstance(value, QuickMethod):
        raise TypeError("quick must be a QuickMethod")
    return value


def _input(ctx: Context, key: str) -> Decimal:
    value = ctx.input(key)
    if not isinstance(value, Decimal):
        raise TypeError(f"{key} must be a Decimal")
    return value


def eligible_by_rate(ctx: Context) -> dict[str, Decimal]:
    """Revenue from eligible supplies including GST/HST, by the rate charged."""
    return {k: _input(ctx, f"revenue.{k}") * (1 + rate) for k, rate in RATE_KEYS.items()}


def rows_used(eligible: dict[str, Decimal]) -> dict[str, str]:
    """The remittance-rate row each supply's revenue is multiplied by. RC4058: when "90% or
    more of the eligible supplies you made in a reporting period were in either a
    participating province or a non-participating province", "only use the rate that you
    would have to use if all eligible supplies were made in" that kind of province, "unless"
    the participating provinces' HST rates differ (restated)."""
    total = sum(eligible.values(), Decimal(0))
    rows = {k: k for k in eligible}
    if total == 0:
        return rows
    hst = {k: v for k, v in eligible.items() if k != "gst_5"}
    if eligible["gst_5"] / total >= Decimal("0.9"):
        return dict.fromkeys(eligible, "gst_5")
    used = [k for k, v in hst.items() if v > 0]
    if sum(hst.values(), Decimal(0)) / total >= Decimal("0.9") and len(used) == 1:
        return dict.fromkeys(eligible, used[0])
    return rows


def register(rules: RuleSet) -> None:
    def column(ctx: Context) -> int:
        if ctx.tax_year.start < QUICK_TABLES_FROM:
            ctx.unsupported(f"quick method rates before {QUICK_TABLES_FROM} weren't researched")
        province = ctx.input("registrant.province")
        _, columns = tables()
        if province not in columns:
            ctx.unsupported(f"no quick method column for a permanent establishment in {province}")
        return columns[str(province)]

    @rules.rule(
        "gst.line_101",
        "Revenue from eligible supplies, including GST/HST (quick method)",
        sources=[
            rc4058("Filling out your GST/HST return using the quick method, line 101"),
            rc4058(
                "Net tax",
                "multiply the revenue from your supplies (including the GST/HST) for the "
                "reporting period by the quick method remittance rate",
            ),
        ],
        basis="inferred",
        note="Taxable revenue at each rate times (1 + the rate), rounded to the nearest "
        "dollar. Zero-rated and exempt supplies and other revenue aren't included.",
    )
    def line_101(ctx: Context) -> Decimal:
        total = sum(eligible_by_rate(ctx).values(), Decimal(0))
        return total.quantize(Decimal(1), rounding=ROUND_HALF_UP)

    @rules.rule(
        "gst.line_103",
        "GST/HST to remit at the quick method rates",
        sources=[
            rc4058(
                "line 103",
                "Multiply the total you entered on line 101 by the remittance rate that applies "
                "for that reporting period.",
            ),
            rc4058(
                "Remittance rates for businesses that provide services, and for businesses "
                "that purchase goods for resale"
            ),
        ],
        basis="inferred",
        note="Each rate's revenue including tax times the remittance rate for the business type "
        "(services, or goods for resale), the permanent establishment's column and the "
        "supply's row, with the 90% rule (data/gst-quick/).",
    )
    def line_103(ctx: Context) -> Decimal:
        cells, _ = tables()
        table, col = _quick(ctx).business_type, column(ctx)
        eligible = eligible_by_rate(ctx)
        rows = rows_used(eligible)
        return sum(
            (amount * cells[table, rows[k], col].rate for k, amount in eligible.items()),
            Decimal(0),
        )

    @rules.rule(
        "gst.line_104",
        "Adjustments to be added to the net tax",
        sources=[rc4058("line 104")],
        note="Other additions entered. There is no meal and entertainment add-back: the quick "
        "method allows no input tax credits on operating expenses.",
    )
    def line_104(ctx: Context) -> Decimal:
        return _input(ctx, "tax.other_additions")

    @rules.rule(
        "gst.line_106",
        "Input tax credits on capital property, and the goods-for-resale credit",
        sources=[
            rc4058(
                "line 106",
                "The quick method remittance rates already take into account the ITCs for "
                "operating expenses and inventory purchases.",
            ),
            rc4058(
                "Claiming input tax credits",
                "purchases of capital assets (other than real property), such as computers and "
                "vehicles",
            ),
        ],
        note="The ITCs entered (capital property only under the quick method), plus, for a "
        "business that buys goods for resale, the credit where the 0% remittance rate applies "
        "(for example 2.8% of GST supplies, including the GST, for a permanent establishment in "
        "Ontario).",
    )
    def line_106(ctx: Context) -> Decimal:
        cells, _ = tables()
        table, col = _quick(ctx).business_type, column(ctx)
        eligible = eligible_by_rate(ctx)
        rows = rows_used(eligible)
        credit = sum(
            (amount * cells[table, rows[k], col].credit for k, amount in eligible.items()),
            Decimal(0),
        )
        return _input(ctx, "tax.input_tax_credits") + credit

    @rules.rule(
        "gst.line_107",
        "Adjustments to be deducted, including the 1% credit",
        sources=[
            rc4058(
                "line 107",
                "If you are entitled to the 1% credit on the first $30,000 of your eligible "
                "supplies, enter the amount of the credit on line 107",
            ),
            rc4058(
                "Credit of 1% on the first $30,000",
                "you are entitled to a 1% credit on the first $30,000 of revenue from your "
                "eligible supplies (including the GST/HST)",
            ),
        ],
        note="1% of this period's eligible revenue including tax, up to what is left of the "
        "fiscal year's first $30,000 after earlier periods, when the election was in effect at "
        "the start of the fiscal year (or the registrant is new); plus other deductions.",
    )
    def line_107(ctx: Context) -> Decimal:
        quick = _quick(ctx)
        column(ctx)  # the same tables' date
        other = _input(ctx, "tax.other_deductions")
        if not quick.credit_eligible:
            return other
        limit = ctx.parameter("ca/quick_method_credit_limit")
        room = max(limit - quick.eligible_revenue_earlier_this_fiscal_year, Decimal(0))
        eligible = sum(eligible_by_rate(ctx).values(), Decimal(0))
        return min(eligible, room) * ctx.parameter("ca/quick_method_credit_rate") + other
