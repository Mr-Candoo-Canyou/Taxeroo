# SPDX-License-Identifier: GPL-3.0-or-later
"""Summary of tax and credits (T2 page 9): lines 770, 840 and 890, and the refund or balance
owing. Sources: docs/research/t2-lines.md, section 7.

The only taxes are Part I (line 700), Part III.1 (line 710) and provincial or
territorial tax (line 760), and the only credits are the dividend refund (line 784) and
instalments paid (line 840).
"""

from __future__ import annotations

from decimal import Decimal

from taxeroo.engine import Context, RuleSet
from taxeroo.t2.sources import t4012


def register(rules: RuleSet) -> None:
    @rules.rule(
        "t2.line_770",
        "Total tax payable",
        sources=[t4012(8, "Refund or balance owing", "total tax payable on line 770")],
        basis="inferred",
        note="Lines 700 to 760 added up: Part I tax (700), Part III.1 tax (710) and "
        "provincial or territorial tax (760). The other federal taxes (lines 705 to 728) are "
        "nil here. No line-770 instruction was read word for word.",
    )
    def line_770(ctx: Context) -> Decimal:
        return sum(ctx.amounts("t2.line_700", "t2.line_710", "t2.line_760"), Decimal(0))

    @rules.rule(
        "t2.line_840",
        "Tax instalments paid",
        sources=[
            t4012(
                8,
                "Line 840",
                "On line 840, report all instalment payments you made for the tax year.",
            )
        ],
    )
    def line_840(ctx: Context) -> Decimal:
        value = ctx.input("payments.instalments")
        if not isinstance(value, Decimal):
            raise TypeError("payments.instalments must be a Decimal")
        return value

    @rules.rule(
        "t2.line_890",
        "Total credits",
        sources=[t4012(8, "Refund or balance owing", "your total credits (line 890)")],
        basis="inferred",
        note="The credits on lines 780 to 840 added up; only the dividend refund (784) and "
        "instalments (840) are supported.",
    )
    def line_890(ctx: Context) -> Decimal:
        return sum(ctx.amounts("t2.line_784", "t2.line_840"), Decimal(0))

    @rules.rule(
        "t2.balance",
        "Balance owing (positive) or refund (negative)",
        sources=[
            t4012(
                8,
                "Refund or balance owing",
                "subtracting all the credits on lines 780 to 840 from the total tax payable on "
                "line 770",
            ),
            t4012(
                8,
                "Refund or balance owing",
                "if the total amount owing at that time is $2 or less, you will not have to "
                "pay that amount",
            ),
        ],
        note="Neither the refund nor the balance owing has a line number in the text read. "
        "The $2 rule is applied by the CRA at assessment, so the amount is shown in full.",
    )
    def balance(ctx: Context) -> Decimal:
        total, credits = ctx.amounts("t2.line_770", "t2.line_890")
        return total - credits
