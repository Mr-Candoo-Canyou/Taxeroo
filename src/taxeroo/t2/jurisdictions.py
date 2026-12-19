# SPDX-License-Identifier: GPL-3.0-or-later
"""Provincial and territorial tax: which rules apply for the return's jurisdiction (T2 line
750), and T2 line 760. Each jurisdiction's own rules live in its module (``territories``,
``ontario``); this module only chooses between them.
"""

from __future__ import annotations

from decimal import Decimal

from taxeroo.engine import Citation, Context, RuleSet
from taxeroo.t2 import ontario, territories
from taxeroo.t2.sources import t4012

#: The rule that holds each supported jurisdiction's net tax for line 760.
TAX_RULES: dict[str, str] = {
    **{code: f"{t.prefix}.tax" for code, t in territories.TERRITORIES.items()},
    "ON": "on.tax",
}

SCHEDULE5_LINE_255 = Citation(
    "CRA, If you have to complete Schedule 5",
    "modified 2026-10-28",
    "page text",
    "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/"
    "provincial-territorial-corporation-tax/you-have-complete-schedule-5.html",
    "When the result is positive, enter the net provincial or territorial tax payable on line "
    "760 of the T2 Corporation Income Tax Return.",
)


def lines(jurisdiction: str) -> tuple[tuple[str, str], ...]:
    """The jurisdiction's own worksheet lines, in order, as (rule, line label)."""
    if jurisdiction == "ON":
        return ontario.LINES
    territory = territories.TERRITORIES.get(jurisdiction)
    return territories.lines(territory) if territory is not None else ()


def register(rules: RuleSet) -> None:
    @rules.rule(
        "t2.line_760",
        "Net provincial and territorial tax payable",
        sources=[
            t4012(8, "Line 760", "enter your provincial or territorial tax payable on line 760"),
            t4012(
                8,
                "Provincial and territorial tax",
                "the corporation is claiming provincial or territorial tax credits, or rebates",
            ),
            SCHEDULE5_LINE_255,
        ],
        note="The tax of the one province or territory where the corporation has a permanent "
        "establishment. No provincial or territorial credits are claimed, so outside Ontario "
        "Schedule 5 isn't required and the tax goes on line 760 directly (T4012 chapter 8: "
        '"If your provincial or territorial jurisdiction is not Quebec or Alberta, and you do '
        'not need to complete Schedule 5,"). An Ontario corporation claiming the Ontario '
        "small business deduction completes Part 2 of Schedule 5, whose line 290 goes to line "
        "255 and, when positive, to line 760. A corporation that qualifies for a provincial "
        "credit (British Columbia's training tax credit, Manitoba's paid work experience tax "
        "credit or a manufacturing and processing credit, say) must claim it in certified "
        "software; Taxeroo doesn't.",
    )
    def line_760(ctx: Context) -> Decimal:
        jurisdiction = ctx.input("corporation.jurisdiction")
        rule = TAX_RULES.get(str(jurisdiction))
        if rule is None:
            ctx.unsupported(f"territorial or provincial tax for {jurisdiction} isn't supported yet")
        return ctx.amount(rule)
