# SPDX-License-Identifier: GPL-3.0-or-later
"""Taxable income (line 360), the small business deduction (lines 405 to 430), the
refundable portion of Part I tax (line 450) and federal Part I tax (lines 550 to 700).

Sources and the reasoning behind the inferred formulas: docs/research/t2-lines.md,
sections 3 to 5, and docs/research/investment-income.md for lines 450 and 604. The business
limit reductions and assignments, and every Part I addition and credit other than the
refundable tax on investment income, the abatement, the small business deduction and the
general tax reduction are nil.
"""

from __future__ import annotations

from decimal import Decimal

from taxeroo.engine import Context, RuleSet, shorter_than_51_weeks
from taxeroo.t2.sources import t2form, t4012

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
            t2form(
                "page 3, amount C", 'Subtotal (amount A minus amount B) (if negative, enter "0")'
            ),
            t2form("line 360", "Taxable income (amount C plus amount D)"),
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
        sources=[
            t4012(4, "Line 405", "is usually the amount entered on line 360."),
            t2form(
                "line 405",
                "Taxable income from line 360 on page 3, minus 100/28 of the amount on line 632* "
                "on page 8, minus 4 times the amount on line 636** on page 8",
            ),
        ],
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
            t2form(
                "line 410, note 1", "For CCPCs that are not associated, enter $500,000 on line 410."
            ),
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
            ),
            t2form("line 422", "The greater of amount E and amount G"),
            t2form(
                "line 415, footnote ***",
                "(total taxable capital employed in Canada for the prior year minus $10,000,000) "
                "x 0.225%.",
            ),
            t2form(
                "line 417, footnote ****",
                "Enter the total adjusted aggregate investment income of the corporation and all "
                "associated corporations",
            ),
            t2form(
                "line 417, footnote ****",
                "for each tax year that ended in the preceding calendar year.",
            ),
        ],
        note="Nil in the MVP profile: taxable capital employed in Canada is $10 million or "
        "less, so amount E is nil, and adjusted aggregate investment income for the tax years "
        "that ended in the preceding calendar year is $50,000 or less, so amount G is nil. "
        "Both are status answers.",
    )
    def line_422(ctx: Context) -> Decimal:
        if ctx.input("status.taxable_capital_over_10_million") is not False:
            ctx.unsupported("taxable capital over $10 million reduces the business limit")
        if ctx.input("status.investment_income_over_50000_last_year") is not False:
            ctx.unsupported(
                "investment income over $50,000 in the tax years that ended in the preceding "
                "calendar year reduces the business limit (line 417)"
            )
        return Decimal(0)

    @rules.rule(
        "t2.line_426",
        "Reduced business limit",
        sources=[
            t4012(
                4,
                "Line 426",
                "Enter the greater amount of the reduction on line 422 and the resulting reduced "
                "business limit on line 426.",
            ),
            t2form(
                "line 426",
                'Reduced business limit (amount C minus amount H) (if negative, enter "0")',
            ),
        ],
        note="Line 410 minus line 422.",
    )
    def line_426(ctx: Context) -> Decimal:
        limit, reduction = ctx.amounts("t2.line_410", "t2.line_422")
        return max(limit - reduction, Decimal(0))

    @rules.rule(
        "t2.business_limit_assigned",
        "Business limit assigned under subsection 125(3.2) (page 4, amount J)",
        sources=[
            t4012(
                4,
                "Line 428",
                "Deduct from line 426 the amount you assign and enter the result on line 428.",
            ),
            t2form(
                "page 4, amount J",
                "Business limit the CCPC assigns under subsection 125(3.2) (from line 515 below)",
            ),
        ],
        note="Nil: no business limit is assigned in the MVP profile (no associated "
        "corporations, no specified corporate income). Ontario's business limit is reduced by "
        "the same amount (Schedule 500, amount 2F).",
    )
    def business_limit_assigned(ctx: Context) -> Decimal:
        return Decimal(0)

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
        note="Line 426 minus the business limit assigned (amount J).",
    )
    def line_428(ctx: Context) -> Decimal:
        reduced, assigned = ctx.amounts("t2.line_426", "t2.business_limit_assigned")
        return reduced - assigned

    @rules.rule(
        "t2.sbd_base",
        "Income eligible for the small business deduction (least of lines 400, 405, 410, 428)",
        sources=[
            t4012(4, "Line 430", "Multiply the least of lines 400, 405, 410, and 428 by 19%."),
            t2form(
                "line 430",
                "Small business deduction – Amount A, B, C, or K, whichever is the least",
            ),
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
        "t2.line_604",
        "Refundable tax on CCPC's investment income",
        sources=[
            t4012(
                7,
                "Line 604",
                "An additional refundable tax of 10 2/3% (ten and two thirds percent) is levied "
                "on the investment income (other than deductible dividends) of a corporation "
                "that is a CCPC (Canadian-controlled private corporation) throughout a tax year",
            ),
            t2form("page 8, amount D", "Aggregate investment income from line 440 on page 6"),
            t2form(
                "page 8, amount F",
                "Amount from line 400, 405, 410, or 428 on page 4, whichever is the least",
            ),
            t2form("page 8, line 604", "10 2/3% of whichever is less: amount D or amount G"),
        ],
        note="10 2/3% of the lesser of aggregate investment income (line 440, amount D) and "
        "taxable income minus the SBD amount (amount G = E − F).",
    )
    def line_604(ctx: Context) -> Decimal:
        aii = ctx.amount("t2.line_440")
        if aii == 0:
            return Decimal(0)
        if ctx.input("status.ccpc_throughout_year") is not True:
            ctx.unsupported("line 604 is for a CCPC throughout the tax year")
        taxable, sbd_base = ctx.amounts("t2.line_360", "t2.sbd_base")
        amount_g = max(taxable - sbd_base, Decimal(0))
        rate = ctx.parameter("ca/refundable_tax_on_investment_income_rate")
        return rate * min(aii, amount_g)

    @rules.rule(
        "t2.line_450",
        "Refundable portion of Part I tax",
        sources=[
            t2form(
                "page 6, line 450",
                "Refundable portion of Part I tax – Amount E, L, or M, whichever is the least.",
            ),
            t2form(
                "page 6, amount M",
                "Part I tax payable minus investment tax credit refund (line 700 minus line "
                "780 from page 9).",
            ),
            t4012(
                7,
                "Line 604",
                "The additional tax may be part of the refundable portion of Part I (part 1) "
                "tax on line 450",
            ),
        ],
        basis="inferred",
        note="The least of E (30 2/3% of line 440, less a foreign tax credit adjustment), L "
        "(30 2/3% of taxable income minus the SBD amount and foreign tax credit gross-ups) "
        "and M (line 700 minus line 780). With no foreign income and no investment tax credit "
        "refund, those adjustments and line 780 are nil. It adds to the non-eligible "
        "refundable dividend tax on hand (line 545), which Taxeroo doesn't track yet.",
    )
    def line_450(ctx: Context) -> Decimal:
        aii = ctx.amount("t2.line_440")
        if aii == 0:
            return Decimal(0)
        if ctx.input("status.ccpc_throughout_year") is not True:
            ctx.unsupported("line 450 is for a CCPC throughout the tax year")
        taxable, sbd_base, part1 = ctx.amounts("t2.line_360", "t2.sbd_base", "t2.line_700")
        rate = ctx.parameter("ca/refundable_portion_rate")
        amount_e = rate * aii
        amount_l = rate * max(taxable - sbd_base, Decimal(0))
        return max(min(amount_e, amount_l, part1), Decimal(0))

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
            t2form("page 5, amount A", "Taxable income from line 360 on page 3"),
            t2form(
                "page 5, amount E",
                "Amount from line 400, 405, 410, or 428 on page 4, whichever is the least",
            ),
            t2form("page 5, amount H", 'Amount A minus amount G (if negative, enter "0")'),
            t2form("page 5, amount I", "Amount H multiplied by 13%"),
        ],
        note="Amount H × 13%, where H is taxable income (A) minus G, the total of amounts B "
        "to F. E is the income eligible for the SBD and F aggregate investment income (line "
        "440); B and C (Schedule 27) and D (personal services business income) are nil.",
    )
    def line_638(ctx: Context) -> Decimal:
        if ctx.input("status.ccpc_throughout_year") is not True:
            ctx.unsupported("line 638 is for CCPCs; line 639 isn't supported yet")
        taxable, sbd_base, aii = ctx.amounts("t2.line_360", "t2.sbd_base", "t2.line_440")
        amount_h = max(taxable - sbd_base - aii, Decimal(0))
        return amount_h * ctx.parameter("ca/general_tax_reduction_rate")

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
            t2form("page 8, line 700", "Part I tax payable – Amount I minus amount K"),
        ],
        note="Line 550 plus the refundable tax on investment income (604), minus the "
        "abatement (608), the SBD (430, amount J on page 8) and the general tax reduction "
        "(638). On the form, amount I adds lines 602 and 604 and other additions to line 550, "
        "and amount K totals the deductions and credits; all of them other than 604, 608, 430 "
        "and 638 are nil here.",
    )
    def line_700(ctx: Context) -> Decimal:
        base, refundable, abatement, sbd, gtr = ctx.amounts(
            "t2.line_550", "t2.line_604", "t2.line_608", "t2.line_430", "t2.line_638"
        )
        return base + refundable - abatement - sbd - gtr
