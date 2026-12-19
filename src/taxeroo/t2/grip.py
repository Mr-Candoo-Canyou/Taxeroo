# SPDX-License-Identifier: GPL-3.0-or-later
"""The general rate income pool (Schedule 53, Part 1) and Part III.1 tax on an excessive
eligible dividend designation (Schedule 55, Part 1; T2 line 710), for a CCPC.

Sources: docs/research/investment-income.md, section 8. Both schedules were read from
copies hosted by CCH: Schedule 53, T2 SCH 53 E (19) (the CRA lists a 2022 edition), and
Schedule 55, T2 SCH 55 E (19). "A Canadian-controlled private corporation (CCPC) ... may pay
eligible dividends to the extent of its general rate income pool (GRIP) without incurring
Part III.1 (Part 3.1) tax." (CRA, General rate income pool.)

Not supported: eligible dividends and section 113 dividends received (lines 200 and 210;
dividends received aren't supported at all yet), becoming a CCPC, amalgamations and
wind-ups (lines 220 to 240, Parts 3 and 4), the adjustment for specified future tax
consequences (Part 2, line 560), which a loss carried back from this year brings, and the
election under subsection 185.1(2) to treat an excessive designation as an ordinary
dividend (Schedule 55, line 180), which is usually made after the Part III.1 assessment.
"""

from __future__ import annotations

from decimal import Decimal

from taxeroo.engine import Citation, Context, RuleSet
from taxeroo.inputs import Schedule4, Schedule53

_SCH53_URL = "https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch53_en.pdf"
_SCH53_EDITION = "T2 SCH 53 E (19), code 1901, 2019 and later years (copy hosted by CCH)"
_SCH55_URL = "https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch55_en.pdf"
_SCH55_EDITION = "T2 SCH 55 E (19), code 0606, 2006 and later tax years (copy hosted by CCH)"
_CRA = "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/"


def sch53(locator: str, quote: str = "") -> Citation:
    return Citation(
        "T2 Schedule 53, General Rate Income Pool (GRIP) Calculation",
        _SCH53_EDITION,
        locator,
        _SCH53_URL,
        quote,
    )


def sch55(locator: str, quote: str = "") -> Citation:
    return Citation(
        "T2 Schedule 55, Part III.1 Tax on Excessive Eligible Dividend Designations",
        _SCH55_EDITION,
        locator,
        _SCH55_URL,
        quote,
    )


CRA_GRIP = Citation(
    "CRA, General rate income pool (GRIP)",
    "modified 2026-09-11",
    "page text",
    _CRA + "eligible-dividends/general-rate-income-pool-grip.html",
    "The GRIP (general rate income pool) is calculated at the end of the tax year. However, a "
    "corporation can pay eligible dividends over the course of the year as long as, at the end "
    "of the year, the eligible dividends paid do not exceed its GRIP (general rate income pool).",
)
CRA_PART_III_1 = Citation(
    "CRA, Part III.1 tax",
    "modified 2025-05-26",
    "page text",
    _CRA + "eligible-dividends/part-1-tax.html",
    "On line 710 of the return, enter the amount of Part III.1 (Part 3.1) tax payable.",
)

#: Schedule 53 rules shown on the worksheet when the return answers [schedule53].
SCHEDULE53_LINES: tuple[tuple[str, str], ...] = (
    ("sch53.line_100", "Sch. 53, 100"),
    ("sch53.line_110", "Sch. 53, 110"),
    ("sch53.line_130", "Sch. 53, 130"),
    ("sch53.line_140", "Sch. 53, 140"),
    ("sch53.line_150", "Sch. 53, 150"),
    ("sch53.line_190", "Sch. 53, 190"),
    ("sch53.line_300", "Sch. 53, 300"),
    ("sch53.line_310", "Sch. 53, 310"),
    ("sch53.line_590", "Sch. 53, 590"),
)
#: Schedule 55 rules shown on the worksheet when the corporation paid eligible dividends.
SCHEDULE55_LINES: tuple[tuple[str, str], ...] = (
    ("sch55.line_160", "Sch. 55, 160"),
    ("sch55.amount_a", "Sch. 55, A"),
)


def _schedule53(ctx: Context) -> Schedule53:
    value = ctx.input("schedule53")
    if not isinstance(value, Schedule53):
        raise TypeError("schedule53 must be a Schedule53")
    return value


def register(rules: RuleSet) -> None:
    @rules.rule(
        "sch53.line_100",
        "GRIP at the end of the previous tax year",
        sources=[sch53("Part 1, line 100")],
        note="From [schedule53]: line 590 of last year's Schedule 53. It can be negative.",
    )
    def line_100(ctx: Context) -> Decimal:
        return _schedule53(ctx).grip_end_of_previous_year

    @rules.rule(
        "sch53.line_110",
        "Taxable income for the year",
        sources=[sch53("Part 1, line 110")],
    )
    def line_110(ctx: Context) -> Decimal:
        return ctx.amount("t2.line_360")

    @rules.rule(
        "sch53.line_130",
        "Least of T2 lines 400, 405, 410 and 428",
        sources=[sch53("Part 1, line 130 (lines 400, 405, 410, and 427 or 428, the least)")],
        note='"If your tax year starts after 2018, use line 428." (Schedule 53, footnote)',
    )
    def line_130(ctx: Context) -> Decimal:
        return ctx.amount("t2.sbd_base")

    @rules.rule(
        "sch53.line_140",
        "Lesser of aggregate investment income (line 440) and taxable income",
        sources=[sch53("Part 1, line 140")],
    )
    def line_140(ctx: Context) -> Decimal:
        return min(ctx.amounts("t2.line_440", "t2.line_360"))

    @rules.rule(
        "sch53.line_150",
        "Income taxable at the general corporate rate",
        sources=[sch53("Part 1, line 150 (line 110 minus amount A, not below 0)")],
        note="Taxable income minus the SBD amount (line 130) and investment income (line 140), "
        "not below 0.",
    )
    def line_150(ctx: Context) -> Decimal:
        taxable, sbd, aii = ctx.amounts("sch53.line_110", "sch53.line_130", "sch53.line_140")
        return max(taxable - sbd - aii, Decimal(0))

    @rules.rule(
        "sch53.line_190",
        "After-tax income (line 150 × the general rate factor)",
        sources=[sch53("Part 1, line 190", "(the general rate factor for the tax year)")],
    )
    def line_190(ctx: Context) -> Decimal:
        return ctx.amount("sch53.line_150") * ctx.parameter("ca/general_rate_factor")

    @rules.rule(
        "sch53.line_300",
        "Eligible dividends paid in the previous tax year",
        sources=[sch53("Part 1, line 300")],
    )
    def line_300(ctx: Context) -> Decimal:
        return _schedule53(ctx).eligible_dividends_paid_previous_year

    @rules.rule(
        "sch53.line_310",
        "Excessive eligible dividend designations made in the previous tax year",
        sources=[sch53("Part 1, line 310")],
    )
    def line_310(ctx: Context) -> Decimal:
        return _schedule53(ctx).excessive_designations_previous_year

    @rules.rule(
        "sch53.line_590",
        "GRIP at the end of the tax year",
        sources=[
            sch53("Part 1, lines 490 and 590"),
            sch53("Part 1, line 590", "Enter this amount on line 160 of Schedule 55"),
            CRA_GRIP,
        ],
        basis="inferred",
        note="Line 100 + line 190 + amount B (dividends received, nil) + line 290 (nil) − "
        "(line 300 − line 310) = line 490, which can be negative; line 590 = line 490 − line "
        "560, with line 560 (specified future tax consequences) nil. A loss carried back "
        "from this year would need Part 2, which isn't supported.",
    )
    def line_590(ctx: Context) -> Decimal:
        losses = ctx.input("schedule4")
        if isinstance(losses, Schedule4) and any(losses.carryback):
            ctx.unsupported(
                "a loss carried back from this year changes earlier years' GRIP (Schedule 53, "
                "Part 2), which isn't supported yet"
            )
        opening, added, paid, excessive = ctx.amounts(
            "sch53.line_100", "sch53.line_190", "sch53.line_300", "sch53.line_310"
        )
        return opening + added - (paid - excessive)

    @rules.rule(
        "sch55.line_160",
        "GRIP at the end of the tax year (Schedule 53, line 590), not below 0",
        sources=[
            sch55(
                "Part 1, line 160",
                "GRIP at the end of the tax year (line 590 of Schedule 53) "
                '(if negative, enter "0")',
            )
        ],
    )
    def line_160(ctx: Context) -> Decimal:
        return max(ctx.amount("sch53.line_590"), Decimal(0))

    @rules.rule(
        "sch55.amount_a",
        "Excessive eligible dividend designation",
        sources=[
            sch55(
                "Part 1, amount A",
                "Excessive eligible dividend designation (line 150 minus line 160)",
            )
        ],
        basis="inferred",
        note="Eligible dividends paid this year (Schedule 3 line 465, which is Schedule 55 "
        "line 150) minus GRIP at the end of the year; not below 0 (the form prints no floor, "
        "but a designation can't be negative).",
    )
    def amount_a(ctx: Context) -> Decimal:
        paid, grip = ctx.amounts("sch3.line_465", "sch55.line_160")
        return max(paid - grip, Decimal(0))

    @rules.rule(
        "t2.line_710",
        "Part III.1 tax on excessive eligible dividend designations",
        sources=[
            sch55(
                "Part 1, line 190",
                "Part III.1 tax on excessive eligible dividend designations – CCPC or DIC "
                "(amount B multiplied by 20%)",
            ),
            sch55("Part 1", "Enter the amount from line 190 on line 710 of the T2 return."),
            CRA_PART_III_1,
        ],
        note="20% of the excessive designation (amount A, less any amount elected under "
        "subsection 185.1(2) on line 180, which Taxeroo doesn't support). Nil when no eligible "
        "dividends were paid.",
    )
    def line_710(ctx: Context) -> Decimal:
        if ctx.amount("sch3.line_465") == 0:
            return Decimal(0)
        return ctx.amount("sch55.amount_a") * ctx.parameter("ca/part_iii_1_tax_rate")
