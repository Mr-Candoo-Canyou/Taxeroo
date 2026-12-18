# SPDX-License-Identifier: GPL-3.0-or-later
"""Schedule 2, Parts 1 and 2: charitable donations, and T2 line 311.

From the form T2 SCH 2 E (20), code 2001, "Charitable Donations and Gifts (2020 and later
tax years)", read from a copy hosted by CCH (third party; the CRA's current edition is
2023, still to be checked), and T4012 (2025), chapter 3, line 311:

- Part 1: amount 1A, the donations at the end of the previous year; line 239, those
  "expired after five tax years"; line 240 = 1A − 239; line 210, "Total charitable donations
  made in the current year", which also goes on line 112 of Schedule 1; amount 1D, the total
  available; line 260, the amount applied, which "cannot be more than amount 2H in Part 2"
  and goes on line 311 of the T2; line 280, the closing balance (1D − 260). Lines 250
  (amalgamation or wind-up) and 255 (acquisition of control) are nil in the MVP profile.
- Part 2: amount 2A = net income for tax purposes × 75%. The additions for gifts of capital
  property, non-qualifying securities and recapture (lines 225 to 235, amount 2F) are nil,
  since the MVP doesn't handle gifts of property. 2H is "amount 1D from Part 1, amount 2G, or
  net income for tax purposes, whichever is the least".
- T4012: "Charitable donations are deducted in the order they were made (first-in,
  first-out rule)." "If you are reporting nil net income or a loss for the year, you cannot
  claim donations to create or increase a loss." "However, you can carry forward unused
  charitable donations and claim them in any of the five following tax years."

Gifts of cultural property, ecologically sensitive land and medicine (Parts 3 to 5, lines
313 and 314) and the provincial food donation credits aren't supported.
"""

from __future__ import annotations

from decimal import Decimal

from taxeroo.engine import Citation, Context, RuleSet, TaxYear
from taxeroo.inputs import Schedule2
from taxeroo.t2.schedule4 import YearRow, expired
from taxeroo.t2.sources import t4012

SCH2_URL = "https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch2_en.pdf"
SCH2_EDITION = "T2 SCH 2 E (20), code 2001, 2020 and later tax years (copy hosted by CCH)"
CARRY_FORWARD_YEARS = 5


def sch2(locator: str, quote: str = "") -> Citation:
    return Citation(
        "T2 Schedule 2, Charitable Donations and Gifts", SCH2_EDITION, locator, SCH2_URL, quote
    )


FIVE_YEARS = t4012(
    3,
    "Line 311",
    "However, you can carry forward unused charitable donations and claim them in any of the "
    "five following tax years.",
)
FIFO = t4012(
    3,
    "Line 311",
    "Charitable donations are deducted in the order they were made (first-in, first-out rule).",
)


def by_year_of_origin(sch: Schedule2, year: TaxYear, applied: Decimal) -> tuple[YearRow, ...]:
    """Apply ``applied`` first-in, first-out: unexpired balances oldest first, then this
    year's donations (line 210). The closing balances add up to line 280."""
    rows = []
    left = applied
    for gift in sch.carried_forward:  # sorted oldest first by the reader
        if expired(gift.year_end, year, CARRY_FORWARD_YEARS):
            rows.append(YearRow(gift.year_end, gift.balance, gift.balance, Decimal(0), Decimal(0)))
            continue
        use = min(gift.balance, left)
        left -= use
        rows.append(YearRow(gift.year_end, gift.balance, Decimal(0), use, gift.balance - use))
    if sch.made > 0:
        use = min(sch.made, left)
        rows.append(YearRow(year.end, sch.made, Decimal(0), use, sch.made - use))
    return tuple(rows)


def _schedule2(ctx: Context) -> Schedule2:
    value = ctx.input("schedule2")
    if not isinstance(value, Schedule2):
        raise TypeError("schedule2 must be a Schedule2")
    return value


def register(rules: RuleSet) -> None:
    @rules.rule(
        "sch2.amount_1a",
        "Charitable donations at the end of the previous tax year",
        sources=[
            sch2("Part 1, amount 1A", "Charitable donations at the end of the previous tax year")
        ],
        note="The total of the balances entered by year of origin.",
    )
    def amount_1a(ctx: Context) -> Decimal:
        return sum((g.balance for g in _schedule2(ctx).carried_forward), Decimal(0))

    @rules.rule(
        "sch2.line_239",
        "Charitable donations expired after five tax years",
        sources=[
            sch2("Part 1, line 239", "Charitable donations expired after five tax years"),
            FIVE_YEARS,
        ],
        basis="inferred",
        note="Balances from tax years ending more than 5 years before this year-end; counting "
        "by dates assumes 12-month years in between.",
    )
    def line_239(ctx: Context) -> Decimal:
        return sum(
            (
                g.balance
                for g in _schedule2(ctx).carried_forward
                if expired(g.year_end, ctx.tax_year, CARRY_FORWARD_YEARS)
            ),
            Decimal(0),
        )

    @rules.rule(
        "sch2.line_240",
        "Charitable donations at the beginning of the current tax year",
        sources=[
            sch2(
                "Part 1, line 240",
                "Charitable donations at the beginning of the current tax year (amount 1A minus "
                "line 239)",
            )
        ],
    )
    def line_240(ctx: Context) -> Decimal:
        opening, gone = ctx.amounts("sch2.amount_1a", "sch2.line_239")
        return opening - gone

    @rules.rule(
        "sch2.line_210",
        "Total charitable donations made in the current year",
        sources=[sch2("Part 1, line 210", "Total charitable donations made in the current year")],
        note="The amount the user enters as schedule2.donations_made.",
    )
    def line_210(ctx: Context) -> Decimal:
        return _schedule2(ctx).made

    @rules.rule(
        "sch2.amount_1d",
        "Total charitable donations available",
        sources=[
            sch2(
                "Part 1, amount 1D",
                "Total charitable donations available (amount 1C minus line 255)",
            )
        ],
        note="Line 240 + line 210; lines 250 (amalgamation or wind-up) and 255 (acquisition "
        "of control) are nil in the MVP profile.",
    )
    def amount_1d(ctx: Context) -> Decimal:
        opening, made = ctx.amounts("sch2.line_240", "sch2.line_210")
        return opening + made

    @rules.rule(
        "sch2.amount_2a",
        "Net income for tax purposes multiplied by 75%",
        sources=[
            sch2("Part 2, amount 2A", "Net income for tax purposes Note 1 multiplied by 75%"),
            t4012(
                3,
                "Line 311",
                "The maximum amount of charitable donations that a corporation can deduct is "
                "equal to 75% of its net income (line 300).",
            ),
        ],
    )
    def amount_2a(ctx: Context) -> Decimal:
        return ctx.amount("t2.line_300") * ctx.parameter("ca/charitable_donation_limit_rate")

    @rules.rule(
        "sch2.amount_2h",
        "Maximum allowable deduction for charitable donations",
        sources=[
            sch2(
                "Part 2, amount 2H",
                "Maximum allowable deduction for charitable donations (enter amount 1D from "
                "Part 1, amount 2G, or net income for tax purposes, whichever is the least)",
            ),
            t4012(
                3,
                "Line 311",
                "If you are reporting nil net income or a loss for the year, you cannot claim "
                "donations to create or increase a loss.",
            ),
        ],
        note="Amount 2G is amount 2A here: the additions for gifts of capital property and "
        "recapture (amount 2F) are nil in the MVP profile. Never less than zero.",
    )
    def amount_2h(ctx: Context) -> Decimal:
        available, limit, income = ctx.amounts("sch2.amount_1d", "sch2.amount_2a", "t2.line_300")
        return max(min(available, limit, income), Decimal(0))

    @rules.rule(
        "sch2.line_260",
        "Amount applied in the current year against taxable income",
        sources=[
            sch2(
                "Part 1, line 260",
                "Amount applied in the current year against taxable income (cannot be more "
                "than amount 2H in Part 2)",
            ),
            FIFO,
        ],
        note='The amount entered, or with apply = "maximum" amount 2H.',
    )
    def line_260(ctx: Context) -> Decimal:
        sch = _schedule2(ctx)
        most = ctx.amount("sch2.amount_2h")
        if sch.apply is None:
            return most
        if sch.apply > most:
            ctx.unsupported(
                f"schedule2.apply {sch.apply} is more than amount 2H ({most}): the donations "
                "available, 75% of net income, and no more than net income"
            )
        return sch.apply

    @rules.rule(
        "sch2.line_280",
        "Charitable donations closing balance",
        sources=[
            sch2(
                "Part 1, line 280",
                "Charitable donations closing balance (amount 1D minus line 260)",
            ),
            FIVE_YEARS,
        ],
    )
    def line_280(ctx: Context) -> Decimal:
        available, applied = ctx.amounts("sch2.amount_1d", "sch2.line_260")
        return available - applied

    @rules.rule(
        "t2.line_311",
        "Charitable donations",
        sources=[
            sch2("Part 1, line 260", "(enter this amount on line 311 of the T2 return)"),
        ],
    )
    def line_311(ctx: Context) -> Decimal:
        return ctx.amount("sch2.line_260")
