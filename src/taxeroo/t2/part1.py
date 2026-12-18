# SPDX-License-Identifier: GPL-3.0-or-later
"""Taxable income (line 360), the small business deduction (lines 405 to 430) and federal
Part I tax (lines 550 to 700) for the MVP profile.

Sources and the reasoning behind the inferred formulas: docs/research/t2-lines.md,
sections 3 to 5. In the MVP profile the deductions between lines 300 and 360, the business
limit reductions and assignments, and every Part I addition and credit other than the
abatement, the small business deduction and the general tax reduction are nil.
"""

from __future__ import annotations

from decimal import Decimal

from taxeroo.engine import Context, RuleSet, shorter_than_51_weeks
from taxeroo.t2.sources import t4012

DAYS_IN_YEAR = Decimal(365)


def register(rules: RuleSet) -> None:
    @rules.rule(
        "t2.line_360",
        "Taxable income",
        sources=[
            t4012(
                3,
                "Line 360",
                "subtract all the deductions you entered on lines 311 to 352 from the net income",
            ),
        ],
        note='Line 300 minus the deductions on lines 311 to 352, plus line 355; "If the '
        'result is a loss, enter "0" on line 360." Of those deductions, only lines 311 '
        "(charitable donations) and 331 (non-capital losses of previous years) are supported; "
        "the others are nil here.",
    )
    def line_360(ctx: Context) -> Decimal:
        income, donations, losses = ctx.amounts("t2.line_300", "t2.line_311", "t2.line_331")
        return max(income - donations - losses, Decimal(0))

    @rules.rule(
        "t2.line_405",
        "Taxable income for the small business deduction",
        sources=[t4012(4, "Line 405", "is usually the amount entered on line 360.")],
        note="The reductions for foreign tax credits (lines 632 and 636) and exempt income "
        "don't arise in the MVP profile.",
    )
    def line_405(ctx: Context) -> Decimal:
        return ctx.amount("t2.line_360")

    @rules.rule(
        "t2.line_410",
        "Business limit",
        sources=[
            t4012(
                4,
                "Line 410",
                "The maximum allowable business limit for a corporation that is not "
                "associated with any other corporation is $500,000.",
            ),
            t4012(4, "Line 410", "based on the number of days in the tax year divided by 365"),
        ],
        note="Prorated when the tax year is shorter than 51 weeks.",
    )
    def line_410(ctx: Context) -> Decimal:
        if ctx.input("status.associated_or_related") is not False:
            ctx.unsupported("an associated corporation shares its business limit (Schedule 23)")
        limit = ctx.parameter("ca/business_limit")
        if shorter_than_51_weeks(ctx.tax_year):
            return limit * Decimal(ctx.tax_year.days) / DAYS_IN_YEAR
        return limit

    @rules.rule(
        "t2.line_422",
        "Business limit reduction",
        sources=[
            t4012(
                4,
                "Lines 422 and 426",
                "the greater of its taxable capital business limit reduction and its passive "
                "income business limit reduction for the year.",
            )
        ],
        basis="inferred",
        note="Nil in the MVP profile: taxable capital employed in Canada is $10 million or "
        "less (the reduction starts above that) and there is no investment income, which "
        "line 400 already checks.",
    )
    def line_422(ctx: Context) -> Decimal:
        if ctx.input("status.taxable_capital_over_10_million") is not False:
            ctx.unsupported("taxable capital over $10 million reduces the business limit")
        ctx.amount("t2.line_400")  # unsupported if there is investment income
        return Decimal(0)

    @rules.rule(
        "t2.line_426",
        "Reduced business limit",
        sources=[t4012(4, "Lines 422 and 426")],
        note="Line 410 minus line 422 (the guide's wording was read in summary only).",
    )
    def line_426(ctx: Context) -> Decimal:
        limit, reduction = ctx.amounts("t2.line_410", "t2.line_422")
        return max(limit - reduction, Decimal(0))

    @rules.rule(
        "t2.line_428",
        "Business limit after assignment",
        sources=[
            t4012(
                4,
                "Line 428",
                "Deduct from line 426 the amount you assign and enter the result on line 428.",
            )
        ],
        note="No business limit is assigned in the MVP profile (no associated corporations).",
    )
    def line_428(ctx: Context) -> Decimal:
        return ctx.amount("t2.line_426")

    @rules.rule(
        "t2.sbd_base",
        "Income eligible for the small business deduction (least of lines 400, 405, 410, 428)",
        sources=[
            t4012(4, "Line 430", "Multiply the least of lines 400, 405, 410, and 428 by 19%.")
        ],
    )
    def sbd_base(ctx: Context) -> Decimal:
        return min(ctx.amounts("t2.line_400", "t2.line_405", "t2.line_410", "t2.line_428"))

    @rules.rule(
        "t2.line_430",
        "Small business deduction",
        sources=[
            t4012(4, "Line 430", "Multiply the least of lines 400, 405, 410, and 428 by 19%."),
            t4012(4, "Line 430", "Enter the result on line 430 and at amount L on page 8"),
        ],
    )
    def line_430(ctx: Context) -> Decimal:
        if ctx.input("status.ccpc_throughout_year") is not True:
            ctx.unsupported("only a CCPC throughout the tax year can claim the SBD")
        return ctx.amount("t2.sbd_base") * ctx.parameter("ca/small_business_deduction_rate")

    @rules.rule(
        "t2.line_550",
        "Base amount of Part I tax",
        sources=[
            t4012(
                7,
                "Line 550",
                "To determine the base amount of Part I (part 1) tax, calculate 38% of the "
                "taxable income from line 360 of page 3.",
            )
        ],
    )
    def line_550(ctx: Context) -> Decimal:
        return ctx.amount("t2.line_360") * ctx.parameter("ca/basic_rate")

    @rules.rule(
        "t2.line_608",
        "Federal tax abatement",
        sources=[
            t4012(
                7,
                "Line 608",
                "The federal tax abatement is equal to 10% of taxable income earned in the "
                "year in a Canadian province or territory.",
            ),
        ],
        basis="inferred",
        note="With a permanent establishment in only one province or territory and none "
        "outside it, the whole of taxable income is deemed earned there (Income Tax "
        "Regulations 402(1), version to 2026-06-14, paraphrased in t2-lines.md section 6), "
        "so the abatement is 10% of line 360.",
    )
    def line_608(ctx: Context) -> Decimal:
        return ctx.amount("t2.line_360") * ctx.parameter("ca/federal_tax_abatement_rate")

    @rules.rule(
        "t2.line_638",
        "General tax reduction for CCPCs",
        sources=[
            t4012(
                5,
                "General tax reduction for CCPCs",
                "A general tax reduction of 13% is available on qualifying income.",
            ),
            t4012(
                5,
                "General tax reduction for CCPCs",
                "Corporations benefit from the "
                "general tax reduction only on taxable income that is subject to a rate "
                "of 38%.",
            ),
            t4012(
                5,
                "General tax reduction for CCPCs",
                "income eligible for the small "
                "business deduction and Canadian manufacturing and processing profits",
            ),
        ],
        basis="inferred",
        note="13% of taxable income (line 360) minus the income eligible for the SBD (the "
        "least of lines 400, 405, 410 and 428). The guide excludes SBD income, M&P profits, "
        "investment income and personal services business income; only SBD income arises in "
        "the MVP profile. The page 5 calculation itself hasn't been read.",
    )
    def line_638(ctx: Context) -> Decimal:
        if ctx.input("status.ccpc_throughout_year") is not True:
            ctx.unsupported("line 638 is for CCPCs; line 639 isn't supported yet")
        taxable, sbd_base = ctx.amounts("t2.line_360", "t2.sbd_base")
        return (taxable - sbd_base) * ctx.parameter("ca/general_tax_reduction_rate")

    @rules.rule(
        "t2.line_700",
        "Part I tax payable",
        sources=[
            t4012(7, "Part I tax payable", "the basic Part I (part 1) tax (amount A)"),
            t4012(7, "Part I tax payable", "minus any allowable deductions and credits (amount M)"),
            t4012(
                8,
                "Line 700",
                "On line 700, enter the amount of Part I (part 1) tax "
                "payable that you determined at amount N of page 7.",
            ),
        ],
        basis="inferred",
        note="Amount A (line 550) minus the abatement (608), the SBD (430) and the general "
        "tax reduction (638). The other additions (amounts B to E and J) and credits are nil "
        "in the MVP profile. The guide doesn't list which lines make up amount M.",
    )
    def line_700(ctx: Context) -> Decimal:
        base, abatement, sbd, gtr = ctx.amounts(
            "t2.line_550", "t2.line_608", "t2.line_430", "t2.line_638"
        )
        return base - abatement - sbd - gtr
