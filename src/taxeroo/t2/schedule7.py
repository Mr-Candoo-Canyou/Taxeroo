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
"""

from __future__ import annotations

from decimal import Decimal

from taxeroo.engine import Context, RuleSet
from taxeroo.t2.sources import sch7, t2form, t4012

#: GIFI revenue items that are investment or property income, or income from other
#: entities: interest and dividends (8090 to 8103), rental (8140 to 8142), realized gains
#: (8210 to 8212) and income from subsidiaries, divisions, joint ventures and partnerships
#: (8232 to 8235).
NON_ACTIVE_GIFI = tuple(
    f"{c}"
    for span in ((8090, 8103), (8140, 8142), (8210, 8212), (8232, 8235))
    for c in range(span[0], span[1] + 1)
)


def register(rules: RuleSet) -> None:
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
        ],
        note="Amount DD, with every amount other than S (line 300) nil in the MVP profile: no "
        "investment, property, foreign, partnership, personal services business or specified "
        "corporate income, and no allowable business investment losses.",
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
                f"GIFI {', '.join(found)}: income other than active business income needs "
                "Schedule 7, which isn't supported yet"
            )
        return max(ctx.amount("t2.line_300"), Decimal(0))
