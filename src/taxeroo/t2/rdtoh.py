# SPDX-License-Identifier: GPL-3.0-or-later
"""Taxable dividends paid (Schedule 3, Part 3), the refundable dividend tax on hand (T2
page 7, lines 520 to 575) and the dividend refund (amounts AA to JJ, line 784).

Sources: docs/research/investment-income.md, section 5. The T2 return (T2 E (22)) and
Schedule 3 (T2 SCH 3 E (21)) were read from copies hosted by CCH; the CRA lists 2026
editions of both. Not supported: Part IV tax on dividends received (which needs Schedule 3,
Parts 1 and 2), balances transferred on an amalgamation or wind-up (lines 525 and 540), and
eligible dividends paid, which need the general rate income pool (Schedule 53) and the Part
III.1 check for an excessive designation.
"""

from __future__ import annotations

from decimal import Decimal

from taxeroo.engine import Citation, Context, RuleSet
from taxeroo.inputs import Schedule3
from taxeroo.t2.schedule7 import t4012_ch6
from taxeroo.t2.sources import T2_EDITION, T2_URL

#: GIFI 3700 "Dividends declared" and 3701 "Cash dividends" (RC4088, Appendix A).
DIVIDENDS_DECLARED = ("3700", "3701")

_SCH3_EDITION = "T2 SCH 3 E (21), code 1903, 2019 and later tax years (copy hosted by CCH)"
_SCH3_URL = "https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch3_en.pdf"


def sch3(locator: str, quote: str = "") -> Citation:
    return Citation(
        "T2 Schedule 3, Dividends Received, Taxable Dividends Paid, and Part IV Tax Calculation",
        _SCH3_EDITION,
        locator,
        _SCH3_URL,
        quote,
    )


def t2page7(locator: str, quote: str = "") -> Citation:
    return Citation("T2 Corporation Income Tax Return", T2_EDITION, locator, T2_URL, quote)


#: Rules shown on the worksheet when the return has a [schedule3] section, in form order.
LINES: tuple[tuple[str, str], ...] = (
    ("sch3.line_460", "Sch. 3, 460"),
    ("sch3.line_465", "Sch. 3, 465"),
    ("sch3.line_470", "Sch. 3, 470"),
    ("t2.line_520", "520"),
    ("t2.line_570", "570"),
    ("t2.line_530", "530"),
    ("t2.line_535", "535"),
    ("t2.line_575", "575"),
    ("t2.line_545", "545"),
    ("t2.dividend_refund_cc", "CC"),
    ("t2.dividend_refund_ff", "FF"),
    ("t2.dividend_refund_ii", "II"),
)


def _schedule3(ctx: Context) -> Schedule3:
    value = ctx.input("schedule3")
    if not isinstance(value, Schedule3):
        raise TypeError("schedule3 must be a Schedule3")
    return value


def register(rules: RuleSet) -> None:
    @rules.rule(
        "sch3.line_460",
        "Taxable dividends paid in the tax year that qualify for a dividend refund",
        sources=[
            sch3(
                "Part 3, line 460",
                "Total taxable dividends paid in the tax year that qualify for a dividend refund",
            ),
            sch3(
                "introduction",
                "taxable dividends paid in the tax year that qualify for a dividend refund (see "
                "page 3)",
            ),
            t4012_ch6(
                "Dividend refund",
                "You have to complete parts 3 and 4 (if they apply) of Schedule 3 to claim a "
                "dividend refund.",
            ),
        ],
        basis="inferred",
        note="From [schedule3]. Without that section, nil when the books show no dividends "
        "declared (GIFI 3700 and 3701), and missing input when they do. Dividends out of the "
        "capital dividend account, capital gains dividends and dividends on shares described "
        "in subsection 129(1.2) don't qualify (Schedule 3, Part 4).",
    )
    def line_460(ctx: Context) -> Decimal:
        if ctx.has_input("schedule3"):
            return _schedule3(ctx).taxable_dividends_paid
        declared = [c for c in DIVIDENDS_DECLARED if ctx.has_input(f"gifi.{c}")]
        if any(ctx.input(f"gifi.{c}") != 0 for c in declared):
            ctx.input("schedule3")  # missing: the dividends paid must be answered
        return Decimal(0)

    @rules.rule(
        "sch3.line_465",
        "Eligible dividends included in line 460",
        sources=[
            sch3(
                "Part 3, line 465",
                "Total eligible dividends paid in the tax year (total of column P plus line 455)",
            )
        ],
        note="Eligible dividends paid aren't supported yet: whether a designation is "
        "excessive depends on the general rate income pool (Schedule 53), and an excessive "
        "one brings Part III.1 tax.",
    )
    def line_465(ctx: Context) -> Decimal:
        if ctx.amount("sch3.line_460") == 0:
            return Decimal(0)
        if _schedule3(ctx).eligible_dividends_paid != 0:
            ctx.unsupported(
                "eligible dividends paid need the general rate income pool (Schedule 53) and "
                "the Part III.1 check, which aren't supported yet"
            )
        return Decimal(0)

    @rules.rule(
        "sch3.line_470",
        "Non-eligible taxable dividends paid in the tax year",
        sources=[
            sch3(
                "Part 3, line 470",
                "Total non-eligible taxable dividends paid in the tax year (line 460 minus line "
                "465)",
            )
        ],
    )
    def line_470(ctx: Context) -> Decimal:
        paid, eligible = ctx.amounts("sch3.line_460", "sch3.line_465")
        return paid - eligible

    def balance_input(name: str, description: str, line: str, quote: str, field: str) -> None:
        @rules.rule(name, description, sources=[t2page7(f"page 7, line {line}", quote)])
        def formula(ctx: Context) -> Decimal:
            value = getattr(_schedule3(ctx), field)
            if not isinstance(value, Decimal):
                raise TypeError(f"schedule3.{field} must be a Decimal")
            return value

    balance_input(
        "t2.line_520",
        "ERDTOH at the end of the previous tax year",
        "520",
        "line 530 of the preceding tax year",
        "erdtoh_end_of_previous_year",
    )
    balance_input(
        "t2.line_570",
        "ERDTOH dividend refund for the previous tax year",
        "570",
        "ERDTOH dividend refund for the previous tax year.",
        "erdtoh_refund_previous_year",
    )
    balance_input(
        "t2.line_575",
        "NERDTOH dividend refund for the previous tax year",
        "575",
        "NERDTOH dividend refund for the previous tax year.",
        "nerdtoh_refund_previous_year",
    )

    @rules.rule(
        "t2.line_535",
        "NERDTOH at the end of the previous tax year",
        sources=[t2page7("page 7, line 535", "line 545 of the preceding tax year")],
        note='Last year\'s line 545; "if negative, enter "0"".',
    )
    def line_535(ctx: Context) -> Decimal:
        return max(_schedule3(ctx).nerdtoh_end_of_previous_year, Decimal(0))

    @rules.rule(
        "t2.line_530",
        "ERDTOH at the end of the tax year",
        sources=[
            t2page7(
                "page 7, line 530",
                "ERDTOH at the end of the tax year (total of amounts A, F, and Q minus amount G)",
            ),
            t4012_ch6("Refundable dividend tax on hand", "(line 520 minus amount G)"),
        ],
        note="Line 520 (A) minus last year's ERDTOH dividend refund (line 570, G), not below "
        "0. The amalgamation transfer (line 525, F) and Part IV tax (Q) are nil: dividends "
        "received aren't supported yet.",
    )
    def line_530(ctx: Context) -> Decimal:
        opening, refunded = ctx.amounts("t2.line_520", "t2.line_570")
        return max(opening - refunded, Decimal(0))

    @rules.rule(
        "t2.line_545",
        "NERDTOH at the end of the tax year",
        sources=[
            t2page7(
                "page 7, line 545",
                "NERDTOH at the end of the tax year (total of amounts B, H, M, and P minus "
                "amount N)",
            ),
            t4012_ch6(
                "Refundable dividend tax on hand", "the refundable portion of Part I (part 1) tax"
            ),
        ],
        note="Line 535 (B) plus the refundable portion of Part I tax (line 450, H), minus last "
        "year's NERDTOH dividend refund (line 575, N), not below 0. The amalgamation transfer "
        "(line 540, M) and Part IV tax (P) are nil.",
    )
    def line_545(ctx: Context) -> Decimal:
        opening, refundable, refunded = ctx.amounts("t2.line_535", "t2.line_450", "t2.line_575")
        return max(opening + refundable - refunded, Decimal(0))

    def rate(ctx: Context) -> Decimal:
        return ctx.parameter("ca/dividend_refund_rate")

    @rules.rule(
        "t2.dividend_refund_cc",
        "Eligible dividend refund (amount CC)",
        sources=[
            t2page7(
                "page 7, amount CC", "Eligible dividend refund (amount AA or BB, whichever is less)"
            ),
            sch3("Part 3, amount 3A", "Line 465 multiplied by 38 1/3%"),
        ],
        note="The lesser of 38 1/3% of eligible dividends paid (AA) and line 530 (BB).",
    )
    def amount_cc(ctx: Context) -> Decimal:
        eligible = ctx.amount("sch3.line_465")
        if eligible == 0:
            return Decimal(0)
        return min(rate(ctx) * eligible, ctx.amount("t2.line_530"))

    @rules.rule(
        "t2.dividend_refund_ff",
        "Non-eligible dividend refund (amount FF)",
        sources=[
            t2page7(
                "page 7, amount FF",
                "Non-eligible dividend refund (amount DD or EE, whichever is less)",
            ),
            sch3("Part 3, amount 3B", "Line 470 multiplied by 38 1/3%"),
        ],
        note="The lesser of 38 1/3% of non-eligible taxable dividends paid (DD) and line 545 (EE).",
    )
    def amount_ff(ctx: Context) -> Decimal:
        paid = ctx.amount("sch3.line_470")
        if paid == 0:
            return Decimal(0)
        return min(rate(ctx) * paid, ctx.amount("t2.line_545"))

    @rules.rule(
        "t2.dividend_refund_ii",
        "Additional non-eligible dividend refund (amount II)",
        sources=[
            t2page7(
                "page 7, amount II",
                "Additional non-eligible dividend refund (amount GG or HH, whichever is less)",
            ),
            t4012_ch6(
                "Dividend refund",
                "38 1/3% of the total of all non-eligible dividends you paid in the year",
            ),
        ],
        note="The lesser of GG (38 1/3% of non-eligible dividends paid minus line 545) and HH "
        "(line 530 minus amount CC), each not below 0: non-eligible dividends can also draw "
        "on ERDTOH.",
    )
    def amount_ii(ctx: Context) -> Decimal:
        paid = ctx.amount("sch3.line_470")
        if paid == 0:
            return Decimal(0)
        erdtoh, nerdtoh, cc = ctx.amounts("t2.line_530", "t2.line_545", "t2.dividend_refund_cc")
        amount_gg = max(rate(ctx) * paid - nerdtoh, Decimal(0))
        amount_hh = max(erdtoh - cc, Decimal(0))
        return min(amount_gg, amount_hh)

    @rules.rule(
        "t2.line_784",
        "Dividend refund",
        sources=[
            t2page7(
                "page 7, amount JJ", "Dividend refund – Amount CC plus amount FF plus amount II."
            ),
            t2page7("page 9, line 784", "Dividend refund from amount JJ on page 7."),
            t4012_ch6(
                "Dividend refund",
                "You have to complete parts 3 and 4 (if they apply) of Schedule 3 to claim a "
                "dividend refund.",
            ),
        ],
        note="Amounts CC + FF + II. Nil when no taxable dividends were paid. The CRA pays it "
        "only if the return is filed within three years of the year-end; it is applied "
        "against other taxes owed first.",
    )
    def line_784(ctx: Context) -> Decimal:
        if ctx.amount("sch3.line_460") == 0:
            return Decimal(0)
        return sum(
            ctx.amounts("t2.dividend_refund_cc", "t2.dividend_refund_ff", "t2.dividend_refund_ii"),
            Decimal(0),
        )
