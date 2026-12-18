# SPDX-License-Identifier: GPL-3.0-or-later
"""Schedule 4, Part 1: non-capital losses, and T2 line 331.

From the form T2 SCH 4 E (21), "Corporation Loss Continuity and Application (2021 and later
tax years)", read from a copy hosted by CCH (third party), and T4012 (2025), chapter 3:

- Current-year non-capital loss (line 110): amount 1A is "Net income (loss) for income tax
  purposes"; amounts 1B to 1F, 1I and 1K (net capital losses, dividends, Part VI.1 tax,
  prospector's shares, non-qualified securities, foreign tax additions, farm losses) are nil
  in the MVP profile; "If amount 1L is negative, enter it on line 110 as a positive."
- Continuity: line 102 = amount 1M (the loss at the end of the previous year) minus line 100
  (expired); line 180 = line 102 + 105 + 110 − 150 − 140 − 130 − 135 − carrybacks. Lines
  105, 135, 140, 150 and the carrybacks (901 to 913) aren't supported yet and are nil.
- "A non-capital loss expires after 20 tax years." "A corporation can choose whether or not
  to deduct an available loss from income in a tax year. ... for each type of loss, deduct
  the oldest loss first."
- Line 130, "Non-capital losses of previous tax years applied in the current tax year (enter
  on line 331 of the T2 return)."
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from decimal import Decimal

from taxeroo.engine import Citation, Context, RuleSet, TaxYear
from taxeroo.inputs import Schedule4
from taxeroo.t2.sources import t4012

SCH4_URL = "https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch4_en.pdf"
SCH4_EDITION = "T2 SCH 4 E (21), code 2101, 2021 and later tax years (copy hosted by CCH)"


def sch4(locator: str, quote: str = "") -> Citation:
    return Citation(
        "T2 Schedule 4, Corporation Loss Continuity and Application",
        SCH4_EDITION,
        locator,
        SCH4_URL,
        quote,
    )


EXPIRY = sch4("Part 1, note 1", "A non-capital loss expires after 20 tax years")
OLDEST_FIRST = sch4("introduction", "for each type of loss, deduct the oldest loss first.")


def expired(year_end: dt.date, year: TaxYear) -> bool:
    """A loss from a tax year that ended more than 20 years before this one ends has expired.

    Inferred from "A non-capital loss expires after 20 tax years": counting by year-end dates
    assumes 12-month tax years in between; short tax years would make a loss expire sooner.
    """
    try:
        cutoff = year.end.replace(year=year.end.year - 20)
    except ValueError:  # February 29
        cutoff = dt.date(year.end.year - 20, 2, 28)
    return year_end < cutoff


@dataclass(frozen=True)
class YearRow:
    """Schedule 4, Part 6: one year of origin."""

    year_end: dt.date
    opening: Decimal
    expired: Decimal
    applied: Decimal
    closing: Decimal


def by_year_of_origin(sch: Schedule4, year: TaxYear, applied: Decimal) -> tuple[YearRow, ...]:
    """Apply ``applied`` to the unexpired losses, oldest first."""
    rows = []
    left = applied
    for loss in sch.losses:  # sorted oldest first by the reader
        if expired(loss.year_end, year):
            rows.append(YearRow(loss.year_end, loss.balance, loss.balance, Decimal(0), Decimal(0)))
            continue
        use = min(loss.balance, left)
        left -= use
        rows.append(YearRow(loss.year_end, loss.balance, Decimal(0), use, loss.balance - use))
    return tuple(rows)


def _schedule4(ctx: Context) -> Schedule4:
    value = ctx.input("schedule4")
    if not isinstance(value, Schedule4):
        raise TypeError("schedule4 must be a Schedule4")
    return value


def register(rules: RuleSet) -> None:
    @rules.rule(
        "sch4.amount_1m",
        "Non-capital loss at the end of the previous tax year",
        sources=[sch4("Part 1, amount 1M", "Non-capital loss at the end of the previous tax year")],
        note="The total of the balances entered by year of origin.",
    )
    def amount_1m(ctx: Context) -> Decimal:
        return sum((loss.balance for loss in _schedule4(ctx).losses), Decimal(0))

    @rules.rule(
        "sch4.line_100",
        "Non-capital loss expired",
        sources=[sch4("Part 1, line 100", "Non-capital loss expired"), EXPIRY],
        basis="inferred",
        note="Balances from tax years ending more than 20 years before this year-end; counting "
        "by dates assumes 12-month years in between.",
    )
    def line_100(ctx: Context) -> Decimal:
        sch = _schedule4(ctx)
        return sum(
            (loss.balance for loss in sch.losses if expired(loss.year_end, ctx.tax_year)),
            Decimal(0),
        )

    @rules.rule(
        "sch4.line_102",
        "Non-capital losses at the beginning of the tax year",
        sources=[sch4("Part 1, line 102", "amount 1M minus line 100")],
    )
    def line_102(ctx: Context) -> Decimal:
        opening, gone = ctx.amounts("sch4.amount_1m", "sch4.line_100")
        return opening - gone

    @rules.rule(
        "sch4.line_110",
        "Current-year non-capital loss",
        sources=[
            sch4("Part 1, amount 1A", "Net income (loss) for income tax purposes"),
            sch4(
                "Part 1, line 110", "If amount 1L is negative, enter it on line 110 as a positive."
            ),
        ],
        note="Amounts 1B to 1F, 1I and 1K are nil in the MVP profile, so 1L is the net loss "
        "on line 300.",
    )
    def line_110(ctx: Context) -> Decimal:
        return max(-ctx.amount("t2.line_300"), Decimal(0))

    @rules.rule(
        "sch4.line_130",
        "Non-capital losses of previous tax years applied in the current tax year",
        sources=[
            sch4(
                "Part 1, line 130",
                "Non-capital losses of previous tax years applied in the current tax year",
            ),
            sch4(
                "introduction",
                "A corporation can choose whether or not to deduct an available "
                "loss from income in a tax year.",
            ),
            OLDEST_FIRST,
        ],
        note='The amount entered, or with apply = "maximum" the lesser of the losses '
        "available (line 102) and net income for tax purposes (line 300); the other "
        "deductions on lines 311 to 352 are nil in the MVP profile.",
    )
    def line_130(ctx: Context) -> Decimal:
        sch = _schedule4(ctx)
        available, income = ctx.amounts("sch4.line_102", "t2.line_300")
        room = max(min(available, income), Decimal(0))
        if sch.apply is None:
            return room
        if sch.apply > room:
            ctx.unsupported(
                f"schedule4.apply {sch.apply} is more than can be applied ({room}): losses "
                "available on line 102, and no more than net income (losses can't create or "
                "increase a loss)"
            )
        return sch.apply

    @rules.rule(
        "sch4.line_180",
        "Closing balance of non-capital losses to be carried forward",
        sources=[
            sch4(
                "Part 1, line 180",
                "Closing balance of non-capital losses to be carried forward to future tax years",
            )
        ],
        note="Line 102 + line 110 − line 130; lines 105, 135, 140, 150 and carrybacks are "
        "nil (not supported yet).",
    )
    def line_180(ctx: Context) -> Decimal:
        opening, current, applied = ctx.amounts("sch4.line_102", "sch4.line_110", "sch4.line_130")
        return opening + current - applied

    @rules.rule(
        "t2.line_331",
        "Non-capital losses of previous tax years",
        sources=[
            t4012(
                3,
                "Line 331",
                "On line 331, enter any non-capital losses carried forward from previous years",
            ),
            sch4("Part 1, line 130", "(enter on line 331 of the T2 return)"),
        ],
    )
    def line_331(ctx: Context) -> Decimal:
        return ctx.amount("sch4.line_130")
