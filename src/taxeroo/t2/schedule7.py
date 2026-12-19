# SPDX-License-Identifier: GPL-3.0-or-later
"""Schedule 7's income eligible for the small business deduction, for T2 line 400.

From Part 6 of the Schedule 7 form, T2 SCH 7 E (21) (copy hosted by CCH): amount S is "Net
income for income tax purposes from line 300 of the T2 return"; amount T (allowable business
investment losses) is added; X (foreign business income, taxable capital gains, net property
income, personal services business and other income) and BB (partnership income, income
under clause 125(1)(a)(i)(B) and the like) are taken off; CC (specified corporate income for
which business limit was assigned) is added back; and amount DD, "Income eligible for the
small business deduction (amount Y minus amount BB, plus amount CC)", goes on line 400, "if
negative, enter "0"".

In the MVP profile, a CCPC whose only income is active business income carried on in
Canada, every amount other than S is nil, so line 400 is net income for tax purposes, or
nil for a loss. Any sign of other income in the GIFI, or a yes to the specified corporate
income question, stops the calculation as unsupported rather than letting this pass.

The one exception so far is interest from Canadian sources (GIFI 8092 to 8094):
Schedule 7, Part 1 makes it aggregate investment income (line 092, T2 line 440), and Part 6
takes it out of line 400 as amount W, "Net property income". Research and the form's lines:
docs/research/investment-income.md.
"""

from __future__ import annotations

from decimal import Decimal

from taxeroo.engine import Citation, Context, RuleSet
from taxeroo.t2.sources import SCH7_EDITION, SCH7_URL, sch7, t2form, t4012

#: Interest from Canadian sources: 8092 "Interest from Canadian bonds and debentures", 8093
#: "Interest from Canadian mortgage loans", 8094 "Interest from other Canadian sources"
#: (RC4088, Appendix A). Treated as income from property (Schedule 7, Part 1, line 032).
INTEREST_GIFI = ("8092", "8093", "8094")

#: GIFI revenue items that are investment or property income, or income from other
#: entities, and aren't supported yet: investment revenue, foreign interest and dividends
#: (8090, 8091, 8095 to 8103), rental (8140 to 8142), realized gains (8210 to 8212) and
#: income from subsidiaries, divisions, joint ventures and partnerships (8232 to 8235).
NON_ACTIVE_GIFI = tuple(
    f"{c}"
    for span in ((8090, 8103), (8140, 8142), (8210, 8212), (8232, 8235))
    for c in range(span[0], span[1] + 1)
    if f"{c}" not in INTEREST_GIFI
)

_T4012_CH6 = (
    "https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/"
    "t2-corporation-income-tax-guide-chapter-6-pages-6-7-t2-return.html"
)


def t4012_ch6(locator: str, quote: str) -> Citation:
    return Citation(
        "T4012 T2 Corporation – Income Tax Guide",
        "2025 guide, T4012(E) Rev. 25, modified 2026-05-28",
        f"Chapter 6, {locator}",
        _T4012_CH6,
        quote,
    )


def _sch7(locator: str) -> Citation:
    return Citation(
        "T2 Schedule 7, Aggregate Investment Income and Income Eligible for the Small "
        "Business Deduction",
        SCH7_EDITION,
        locator,
        SCH7_URL,
    )


def register(rules: RuleSet) -> None:
    @rules.rule(
        "sch7.line_032",
        "Total income from property (Schedule 7, Part 1, line 032)",
        sources=[
            sch7("Part 1", "Aggregate investment income is all world source income."),
            _sch7("Part 1, line 032, Total income from property"),
            _sch7("Part 6, note 10, Net of related expenses"),
        ],
        basis="inferred",
        note="Interest from Canadian sources in the books (GIFI 8092, 8093 and 8094), less the "
        "expenses related to it that the books deducted ([schedule7] related_expenses). Only "
        "this kind of income from property is supported; interest that pertains to the "
        "business itself (on overdue trade receivables, say) belongs with business income.",
    )
    def line_032(ctx: Context) -> Decimal:
        interest = sum(
            (_gifi(ctx, c) for c in INTEREST_GIFI if ctx.has_input(f"gifi.{c}")), Decimal(0)
        )
        if interest == 0:
            return Decimal(0)
        if interest < 0:
            ctx.unsupported("negative interest income in the GIFI")
        expenses = ctx.input("schedule7.related_expenses")
        if not isinstance(expenses, Decimal):
            raise TypeError("schedule7.related_expenses must be a Decimal")
        if expenses > interest:
            ctx.unsupported("a loss from property (Schedule 7, line 082) isn't supported yet")
        return interest - expenses

    @rules.rule(
        "sch7.line_092",
        "Aggregate investment income (Schedule 7, Part 1, line 092)",
        sources=[
            _sch7("Part 1, line 092 (amount E minus line 082, enter on line 440 of the T2)"),
            t4012_ch6(
                "Lines 440, 445, and 450",
                "enter the amount of aggregate investment income that you determined on line "
                "092 of Schedule 7.",
            ),
        ],
        note="Amount E (B, the eligible taxable capital gains, plus D, line 032 less lines 042 "
        "to 072) minus line 082, losses from property; not below 0. With Canadian interest "
        "as the only investment income, every line but 032 is nil.",
    )
    def line_092(ctx: Context) -> Decimal:
        return max(ctx.amount("sch7.line_032"), Decimal(0))

    @rules.rule(
        "sch7.amount_w",
        "Net property income (Schedule 7, Part 6, amount W)",
        sources=[_sch7("Part 6, amount W (line 032 minus lines 042, 052 and 082 in Part 1)")],
        note="Line 032 less exempt income (042), AgriInvest amounts (052) and losses from "
        "property (082), all nil here.",
    )
    def amount_w(ctx: Context) -> Decimal:
        return ctx.amount("sch7.line_032")

    @rules.rule(
        "sch7.line_745",
        "Adjusted aggregate investment income (Schedule 7, Part 2, line 745)",
        sources=[
            _sch7("Part 2, lines 715 and 745"),
            t4012_ch6(
                "Schedule 7, Part 2",
                "is used to calculate the small business deduction for tax years starting "
                "after 2018",
            ),
        ],
        note="Line 715 (total income from property) less 720 to 740, plus 741: here the "
        "interest from line 032. It doesn't change this year's tax; next year's return uses "
        "it on line 417 (the passive income business limit reduction, over $50,000), which "
        "Taxeroo asks as a status answer.",
    )
    def line_745(ctx: Context) -> Decimal:
        return max(ctx.amount("sch7.line_032"), Decimal(0))

    @rules.rule(
        "t2.line_440",
        "Aggregate investment income",
        sources=[
            t4012_ch6(
                "Lines 440, 445, and 450",
                "enter the amount of aggregate investment income that you determined on line "
                "092 of Schedule 7.",
            ),
        ],
    )
    def line_440(ctx: Context) -> Decimal:
        return ctx.amount("sch7.line_092")

    @rules.rule(
        "t2.line_400",
        "Income from active business carried on in Canada",
        sources=[
            t4012(
                4,
                "Line 400",
                "On line 400, enter the total active business income you calculated on Schedule 7.",
            ),
            t2form("line 400", "Income eligible for the small business deduction from Schedule 7"),
            sch7(
                "Part 6, amount S",
                "Net income for income tax purposes from line 300 of the T2 return",
            ),
            sch7(
                "Part 6, amount DD",
                "Income eligible for the small business deduction (amount Y minus amount BB, plus "
                "amount CC)",
            ),
            sch7("Part 6, amount DD", 'if negative, enter "0"'),
            t4012(
                4,
                "Line 400, Specified corporate income",
                "the income would not be considered as being eligible for the SBD (small "
                "business deduction) unless certain conditions are met.",
            ),
            _sch7("Part 6, amounts U to Y"),
        ],
        note="Amount DD: line 300 (S) minus net property income (W, Canadian interest), not "
        "below 0. Every other amount is nil: no foreign, partnership, personal services "
        "business or specified corporate income, no taxable capital gains and no allowable "
        "business investment losses.",
    )
    def line_400(ctx: Context) -> Decimal:
        if ctx.input("status.specified_corporate_income") is not False:
            ctx.unsupported(
                "specified corporate income (services or property to a private corporation in "
                "which the corporation, a shareholder or a non-arm's-length person has an "
                "interest) needs Schedule 7, Part 7"
            )
        found = [c for c in NON_ACTIVE_GIFI if ctx.has_input(f"gifi.{c}")]
        found = [c for c in found if ctx.input(f"gifi.{c}") != 0]
        if found:
            ctx.unsupported(
                f"GIFI {', '.join(found)}: income other than active business income and "
                "Canadian interest (GIFI 8092 to 8094) isn't supported yet"
            )
        income, property = ctx.amounts("t2.line_300", "sch7.amount_w")
        return max(income - property, Decimal(0))


def _gifi(ctx: Context, code: str) -> Decimal:
    value = ctx.input(f"gifi.{code}")
    if not isinstance(value, Decimal):
        raise TypeError(f"gifi.{code} must be a Decimal")
    return value
