# SPDX-License-Identifier: GPL-3.0-or-later
"""Ontario income tax for a corporation whose only permanent establishment is in Ontario.
Sources and reasoning: docs/research/ontario.md.

Ontario doesn't tax at a lower and a higher rate the way the territories do. Schedule 500
charges basic income tax on Ontario taxable income (Part 1) and subtracts the Ontario small
business deduction (Part 2); Schedule 5 nets them (lines 270 and 402) and its line 290
carries the result, through line 255, to T2 line 760.

- The small business deduction rate changed on July 1, 2026 (8.3% to 9.3%, S.O. 2026, c. 2,
  Sched. 15, s. 2). The Taxation Act sets both rates as sums of day-weighted clauses, which
  is what the engine's proration by days does.
- Ontario's business limit isn't reduced for passive income (Taxation Act s. 31(1)), so it
  starts from T2 line 410, not line 428.
- Corporate minimum tax, the special additional tax on life insurers and every Ontario
  credit are outside the MVP profile.
"""

from __future__ import annotations

from decimal import Decimal

from taxeroo.engine import Citation, Context, RuleSet
from taxeroo.t2.sources import t4012

PREFIX = "on"

_SCH500_EDITION = (
    "T2 SCH 500 E (20), 2020 and later tax years (copy hosted by CCH); the CRA's newest "
    "edition, 2023, wasn't read"
)
_SCH500_URL = "https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch500_en.pdf"
_SCH5_EDITION = "T2 SCH 5 E (21), code 2101, 2021 and later tax years (copy hosted by CCH)"
_SCH5_URL = "https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch5_en.pdf"
_ACT_URL = "https://www.ontario.ca/laws/statute/07t11"
_ACT_EDITION = "e-Laws consolidation from 2024-05-16 (last amendment 2024, c. 12, Sched. 9)"
_AMENDING_URL = "https://www.ontario.ca/laws/statute/s26002"
_PT = (
    "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/"
    "provincial-territorial-corporation-tax/"
)
_CRA_ON = _PT + "ontario-provincial-corporation-tax.html"
_CRA_SBD = _PT + "ontario-provincial-corporation-tax/ontario-small-business-deduction.html"
_CRA_CMT = _PT + "ontario-provincial-corporation-tax/ontario-corporate-minimum-tax.html"


def sch500(locator: str, quote: str = "") -> Citation:
    return Citation(
        "T2 Schedule 500, Ontario Corporation Tax Calculation",
        _SCH500_EDITION,
        locator,
        _SCH500_URL,
        quote,
    )


def sch5(locator: str, quote: str = "") -> Citation:
    return Citation(
        "T2 Schedule 5, Tax Calculation Supplementary – Corporations",
        _SCH5_EDITION,
        locator,
        _SCH5_URL,
        quote,
    )


def act(section: str, quote: str = "") -> Citation:
    return Citation(
        "Taxation Act, 2007 (Ontario), S.O. 2007, c. 11, Sched. A",
        _ACT_EDITION,
        section,
        _ACT_URL,
        quote,
    )


def _cra(url: str, title: str, date: str, quote: str) -> Citation:
    return Citation(title, f"modified {date}", "page text", url, quote)


AMENDMENT_2026 = Citation(
    "Plan to Protect Ontario Act (Budget Measures), 2026, S.O. 2026, c. 2",
    "as enacted, assented to 2026-04-24; Sched. 15, s. 2 in force 2026-07-01",
    "Schedule 15, s. 2 (Taxation Act, 2007, s. 31(4)(e) and (f))",
    _AMENDING_URL,
    "9.3 per cent multiplied by the ratio of the number of days in the taxation year that are "
    "after June 30, 2026",
)
CRA_BASIC_RATE = _cra(
    _CRA_ON,
    "CRA, Ontario – Provincial corporation tax",
    "2026-10-20",
    "The Ontario basic income tax rate is 11.5%.",
)
CRA_SBD_RATE = _cra(
    _CRA_SBD,
    "CRA, Ontario small business deduction",
    "2026-10-20",
    "the small business deduction rate (9.3% effective July 1, 2026) for the year, resulting "
    "in a lower tax rate of 2.2%. These rates were previously 8.3% and 3.2%.",
)
CRA_PRORATION = _cra(
    _CRA_SBD,
    "CRA, Ontario small business deduction",
    "2026-10-20",
    "If the rate changes during the tax year, you have to base your calculation on the number "
    "of days in the year that each rate is in effect.",
)
CRA_CAP = _cra(
    _CRA_SBD,
    "CRA, Ontario small business deduction",
    "2026-10-20",
    "Ontario small business income cannot exceed Ontario taxable income.",
)
CRA_NO_PASSIVE = _cra(
    _CRA_SBD,
    "CRA, Ontario small business deduction",
    "2026-10-20",
    "The Ontario small business limit is not subject to the federal passive income business "
    "limit reduction.",
)
CRA_TAXABLE_CAPITAL = _cra(
    _CRA_SBD,
    "CRA, Ontario small business deduction",
    "2026-10-20",
    "The Ontario small business deduction is phased out for CCPCs (Canadian-controlled "
    "private corporations) (including associated corporations) with taxable capital employed "
    "in Canada of more than $10 million in the previous tax year.",
)
CRA_MINIMUM_TAX = _cra(
    _CRA_CMT,
    "CRA, Ontario corporate minimum tax",
    "2026-10-28",
    "A corporation is subject to corporate minimum tax if its total assets are $50 million or "
    "more and its total revenue is $100 million or more",
)

#: Corporate minimum tax thresholds (CRA_MINIMUM_TAX). Used only to refuse a return as out of
#: scope, not to calculate anything.
MINIMUM_TAX_ASSETS = Decimal(50_000_000)
MINIMUM_TAX_REVENUE = Decimal(100_000_000)

#: Worksheet order: (rule, line label).
LINES: tuple[tuple[str, str], ...] = (
    ("on.taxable_income", "Sch. 500, 1A"),
    ("on.basic_tax", "Sch. 5, 270"),
    ("on.taxable_capital_reduction", "Sch. 500, 2E"),
    ("on.business_limit", "Sch. 500, 2G"),
    ("on.amount_2h", "Sch. 500, 2H"),
    ("on.domestic_factor", "Sch. 500, 2I"),
    ("on.small_business_income", "Sch. 500, 2L"),
    ("on.small_business_deduction", "Sch. 5, 402"),
    ("on.tax", "Sch. 5, 290"),
)


def register(rules: RuleSet) -> None:
    def require(ctx: Context) -> None:
        jurisdiction = ctx.input("corporation.jurisdiction")
        if jurisdiction != "ON":
            ctx.unsupported(f"Ontario tax doesn't apply: the jurisdiction is {jurisdiction}")

    @rules.rule(
        "on.taxable_income",
        "Ontario taxable income (Schedule 500, amount 1A)",
        sources=[
            sch500("Part 1, amount 1A and note 1"),
            act(
                "s. 29(1)",
                "calculated by multiplying its Ontario taxable income for the year by its basic "
                "rate of tax",
            ),
        ],
        note="With a permanent establishment only in Ontario, note 1 of Schedule 500 takes "
        "line 360 of the T2 (otherwise the taxable income allocated to Ontario on Schedule 5, "
        "Part 1).",
    )
    def taxable_income(ctx: Context) -> Decimal:
        require(ctx)
        return ctx.amount("t2.line_360")

    @rules.rule(
        "on.basic_tax",
        "Ontario basic income tax (Schedule 500 amount 1C; Schedule 5, line 270)",
        sources=[
            sch500("Part 1, amounts 1B and 1C"),
            sch5("Part 2, Ontario, line 270", "Ontario basic income tax (from Schedule 500)"),
            act(
                "s. 29(2)(c)",
                "11.5 per cent multiplied by the ratio of the number of days in the taxation "
                "year that are after June 30, 2011",
            ),
            CRA_BASIC_RATE,
        ],
        note="Ontario taxable income times the basic rate, split by days if the rate changes "
        "during the year (the Act's rate is a sum of day-weighted clauses).",
    )
    def basic_tax(ctx: Context) -> Decimal:
        return ctx.prorated("ca-on/basic_rate", ctx.amount("on.taxable_income"))

    @rules.rule(
        "on.taxable_capital_reduction",
        "Taxable capital reduction of the Ontario business limit (Schedule 500, amount 2E)",
        sources=[
            sch500("Part 2, amounts 2D and 2E"),
            act("s. 31(5.5.1)", "A × (B/$90,000)"),
            CRA_TAXABLE_CAPITAL,
        ],
        note="Nil in the MVP profile: taxable capital employed in Canada in the previous tax "
        "year is $10 million or less (a status answer), so T2 line 415 is nil.",
    )
    def taxable_capital_reduction(ctx: Context) -> Decimal:
        require(ctx)
        if ctx.input("status.taxable_capital_over_10_million") is not False:
            ctx.unsupported("taxable capital over $10 million reduces the Ontario business limit")
        return Decimal(0)

    @rules.rule(
        "on.business_limit",
        "Ontario business limit after reductions (Schedule 500, amount 2G)",
        sources=[
            sch500("Part 2, amounts 2C, 2F and 2G"),
            act(
                "s. 31(5)",
                "a corporation's Ontario business limit for a taxation year is $500,000 unless "
                "the corporation is associated",
            ),
            act(
                "s. 31(5.6)",
                "assigns to another corporation all or any portion of its business limit for a "
                "taxation year under subsection 125 (3.2)",
            ),
            act("s. 31(1)", "without reference to subsection 125 (5.1) of that Act."),
            CRA_NO_PASSIVE,
        ],
        basis="inferred",
        note="T2 line 410 (2C), minus the taxable capital reduction (2E) and the business "
        "limit assigned under subsection 125(3.2) (2F, read as T2 line 515, page 4 amount J; "
        "the 2020 form copy's label for line 515 wasn't quoted). Starting from line 410, "
        "not 428, leaves out the federal passive income reduction, which Ontario doesn't "
        "apply. Line 410 is prorated for a year shorter than 51 weeks; whether the Act "
        "prorates the Ontario limit the same way is an open item (ontario.md). Checks that "
        "Ontario's limit equals the federal one, since the form uses line 410.",
    )
    def business_limit(ctx: Context) -> Decimal:
        require(ctx)
        if ctx.parameter("ca-on/business_limit") != ctx.parameter("ca/business_limit"):
            ctx.unsupported("Ontario's business limit differs from the federal one")
        limit, reduction, assigned = ctx.amounts(
            "t2.line_410", "on.taxable_capital_reduction", "t2.business_limit_assigned"
        )
        return max(limit - reduction - assigned, Decimal(0))

    @rules.rule(
        "on.amount_2h",
        "Least of T2 lines 400 and 405 and the Ontario business limit (Schedule 500, 2H)",
        sources=[
            sch500("Part 2, amounts 2A, 2B and 2H", "whichever is the least"),
            act("s. 31(3)"),
        ],
        note="Schedule 500 takes 2A from T2 line 400 and 2B from line 405 (the amounts under "
        "paragraphs 125(1)(a) and (b) of the federal Act, as s. 31(3) puts it).",
    )
    def amount_2h(ctx: Context) -> Decimal:
        return min(ctx.amounts("t2.line_400", "t2.line_405", "on.business_limit"))

    @rules.rule(
        "on.domestic_factor",
        "Ontario domestic factor (Schedule 500, amount 2I)",
        sources=[sch500("Part 2, amount 2I and notes 3 and 4"), act("s. 26(2)")],
        basis="inferred",
        note="Ontario taxable income over taxable income earned in all provinces and "
        "territories. With a permanent establishment only in Ontario the whole of taxable "
        "income is deemed earned there (Income Tax Regulations 402(1)), so the factor is 1; "
        "when taxable income isn't positive the Act's denominator is $1,000 and the factor "
        "is 0.",
    )
    def domestic_factor(ctx: Context) -> Decimal:
        return Decimal(1) if ctx.amount("on.taxable_income") > 0 else Decimal(0)

    @rules.rule(
        "on.small_business_income",
        "Ontario small business income (Schedule 500, amount 2L)",
        sources=[
            sch500("Part 2, amounts 2J, 2K and 2L"),
            act("s. 31(3)"),
            CRA_CAP,
        ],
        note="The lesser of 2H times the domestic factor (2J) and Ontario taxable income (2K).",
    )
    def small_business_income(ctx: Context) -> Decimal:
        least, factor, taxable = ctx.amounts(
            "on.amount_2h", "on.domestic_factor", "on.taxable_income"
        )
        return min(least * factor, taxable)

    @rules.rule(
        "on.small_business_deduction",
        "Ontario small business deduction (Schedule 500 amount 2O; Schedule 5, line 402)",
        sources=[
            sch500("Part 2, amounts 2M to 2O"),
            sch5(
                "Part 2, Ontario, line 402", "Ontario small business deduction (from Schedule 500)"
            ),
            act(
                "s. 31(2)",
                "the amount determined by multiplying its Ontario small business income for the "
                "year by its small business deduction rate",
            ),
            AMENDMENT_2026,
            CRA_SBD_RATE,
            CRA_PRORATION,
        ],
        note="Ontario small business income times the small business deduction rate, split by "
        "days: 8.3% for days before July 1, 2026 and 9.3% after (s. 31(4)(e) and (f)). "
        "Schedule 500's 2020 edition prints the split at the previous change (8% and 8.3% at "
        "January 1, 2020).",
    )
    def small_business_deduction(ctx: Context) -> Decimal:
        if ctx.input("status.ccpc_throughout_year") is not True:
            ctx.unsupported("only a CCPC throughout the tax year can claim the Ontario SBD")
        return ctx.prorated(
            "ca-on/small_business_deduction_rate", ctx.amount("on.small_business_income")
        )

    @rules.rule(
        "on.tax",
        "Net Ontario tax payable (Schedule 5, line 290)",
        sources=[
            sch5("Part 2, Ontario, amount 5A", "line 270 minus line 402"),
            sch5("Part 2, Ontario, line 290", "Include this amount on line 255 on page 8."),
            t4012(8, "Ontario", "is claiming the Ontario small business deduction"),
            CRA_MINIMUM_TAX,
        ],
        basis="inferred",
        note="Line 270 minus line 402 (amount 5A). Every other Ontario item on Schedule 5 is "
        "nil in the MVP profile: transitional tax debits and the R&D recapture (276, 277), the "
        "non-refundable credits (404 to 420), corporate minimum tax and the special additional "
        "tax (278, 280), and the refundable credits (450 to 472). A corporation that qualifies "
        "for an Ontario credit, such as the co-operative education tax credit, must claim it "
        "in certified software; Taxeroo doesn't. A return whose GIFI total assets (2599) reach "
        "$50 million and total revenue (8299) $100 million is refused, since corporate minimum "
        "tax may apply.",
    )
    def tax(ctx: Context) -> Decimal:
        assets = ctx.input("gifi.2599")
        revenue = ctx.input("gifi.8299")
        if (
            isinstance(assets, Decimal)
            and isinstance(revenue, Decimal)
            and assets >= MINIMUM_TAX_ASSETS
            and revenue >= MINIMUM_TAX_REVENUE
        ):
            ctx.unsupported(
                "total assets of $50 million or more and total revenue of $100 million or more: "
                "Ontario corporate minimum tax (Schedule 510) may apply"
            )
        basic, deduction = ctx.amounts("on.basic_tax", "on.small_business_deduction")
        return basic - deduction
