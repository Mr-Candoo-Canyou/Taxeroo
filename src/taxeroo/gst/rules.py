# SPDX-License-Identifier: GPL-3.0-or-later
"""The GST/HST return's lines, regular method. Sources: docs/research/gst-hst.md, section 1,
from the CRA's "Instructions for preparing a GST/HST return" (modified 2021-04-27, read in
full) and RC4022.

Facts the rules read (``taxeroo.gst.prepare`` builds them): ``revenue.<key>`` and
``tax.<key>`` from ``gst-hst.toml``.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from taxeroo.engine import Citation, Context, RuleSet
from taxeroo.gst.inputs import REVENUE_KEYS

_INSTR = (
    "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/gst-hst-businesses/"
    "complete-file-instructions.html"
)


def instr(line: str, quote: str = "") -> Citation:
    return Citation(
        "CRA, Instructions for preparing a GST/HST return",
        "modified 2021-04-27",
        f"Line {line}",
        _INSTR,
        quote,
    )


def _input(ctx: Context, key: str) -> Decimal:
    value = ctx.input(key)
    if not isinstance(value, Decimal):
        raise TypeError(f"{key} must be a Decimal")
    return value


def ruleset(method: str = "regular") -> RuleSet:
    """Every GST/HST rule for the method: the quick method replaces lines 101, 103, 104, 106
    and 107 (``taxeroo.gst.quick``)."""
    rules = RuleSet()
    register(rules, regular=method == "regular")
    if method == "quick":
        from taxeroo.gst import quick

        quick.register(rules)
    return rules


def register(rules: RuleSet, *, regular: bool = True) -> None:
    def entered(name: str, line: str, description: str, key: str, quote: str) -> None:
        @rules.rule(
            name, description, sources=[instr(line, quote)], note=f"From gst-hst.toml: {key}."
        )
        def formula(ctx: Context) -> Decimal:
            return _input(ctx, key)

    def total(name: str, line: str, description: str, quote: str, *parts: str) -> None:
        @rules.rule(name, description, sources=[instr(line, quote)])
        def formula(ctx: Context) -> Decimal:
            return sum(ctx.amounts(*parts), Decimal(0))

    if regular:

        @rules.rule(
            "gst.line_101",
            "Sales and other revenue",
            sources=[
                instr(
                    "101",
                    "Enter the total amount of revenue from supplies of property and services, "
                    "including zero-rated and exempt supplies, and other revenue for the reporting "
                    "period.",
                ),
                instr("101", "Round off the amount to the nearest dollar."),
            ],
            note="Taxable revenue at each rate, zero-rated and exempt supplies and other revenue, "
            "without GST/HST or provincial sales tax, rounded to the nearest dollar (halves up, "
            "Taxeroo's choice; the instructions don't say).",
        )
        def line_101(ctx: Context) -> Decimal:
            revenue = sum((_input(ctx, f"revenue.{k}") for k in REVENUE_KEYS), Decimal(0))
            return revenue.quantize(Decimal(1), rounding=ROUND_HALF_UP)

        entered(
            "gst.line_103",
            "103",
            "GST/HST collected or collectible",
            "tax.collected",
            "Enter all GST/HST you were required to collect as well as all amounts of GST/HST "
            "collected on your supplies of property and services.",
        )

        @rules.rule(
            "gst.line_104",
            "Adjustments to be added to the net tax",
            sources=[
                instr(
                    "104",
                    "Complete this line only if you have to make adjustments to increase the "
                    "amount of your net tax for the reporting period. Enter the total of all "
                    "adjustments.",
                ),
                instr(
                    "104",
                    "once a year you have to add 50% (or 20% for long-haul truck drivers) of those "
                    "credits to your net tax.",
                ),
            ],
            note="50% of the input tax credits claimed in full on meal and entertainment expenses "
            "(the yearly add-back), plus any other additions entered. The 20% for long-haul "
            "truck drivers isn't supported.",
        )
        def line_104(ctx: Context) -> Decimal:
            meals = _input(ctx, "tax.meals_entertainment_itcs_claimed_in_full")
            rate = ctx.parameter("ca/meals_entertainment_itc_addback_rate")
            return meals * rate + _input(ctx, "tax.other_additions")

    total(
        "gst.line_105",
        "105",
        "Total GST/HST and adjustments for the period",
        "add line 103 and line 104, and enter the result on line 105.",
        "gst.line_103",
        "gst.line_104",
    )
    if regular:
        entered(
            "gst.line_106",
            "106",
            "Input tax credits (ITCs) for the period",
            "tax.input_tax_credits",
            "to the extent they are for consumption, use, or supply in the course of your "
            "commercial activities.",
        )
        entered(
            "gst.line_107",
            "107",
            "Adjustments to be deducted",
            "tax.other_deductions",
            "Complete this line if you have adjustments that decrease the amount of your net tax "
            "for the reporting period. Enter the total of all adjustments.",
        )

    total(
        "gst.line_108",
        "108",
        "Total ITCs and adjustments",
        "add line 106 and line 107, and enter the result on line 108.",
        "gst.line_106",
        "gst.line_107",
    )

    @rules.rule(
        "gst.line_109",
        "Net tax",
        sources=[
            instr(
                "109",
                "subtract line 108 from line 105 and enter the amount on line 109. This is your "
                "net tax.",
            )
        ],
    )
    def line_109(ctx: Context) -> Decimal:
        collected, credits = ctx.amounts("gst.line_105", "gst.line_108")
        return collected - credits

    entered(
        "gst.line_110",
        "110",
        "Instalments and other annual filer payments",
        "tax.instalments",
        "Enter the total amount of the quarterly instalments you paid in the year.",
    )
    entered(
        "gst.line_111",
        "111",
        "Rebates",
        "tax.rebates",
        "Enter the total amount of the rebate(s) you are claiming.",
    )
    total(
        "gst.line_112",
        "112",
        "Total other credits",
        "Add line 110 and line 111, and enter the result on line 112.",
        "gst.line_110",
        "gst.line_111",
    )

    @rules.rule(
        "gst.line_113a",
        "Balance (line 109 minus line 112)",
        sources=[
            instr("113 A", "Subtract line 112 from line 109, and enter the result on line 113 A.")
        ],
    )
    def line_113a(ctx: Context) -> Decimal:
        net, credits = ctx.amounts("gst.line_109", "gst.line_112")
        return net - credits

    entered(
        "gst.line_205",
        "205",
        "GST/HST due on acquisition of taxable real property",
        "tax.real_property",
        "Enter the amount of the GST/HST due on the purchase of real property or emission "
        "allowances on this line.",
    )
    entered(
        "gst.line_405",
        "405",
        "Other GST/HST to be self-assessed",
        "tax.self_assessed",
        "Enter on line 405 the total amount of the GST/HST due on imported property or services.",
    )
    total(
        "gst.line_113b",
        "113 B",
        "Total other debits (lines 205 and 405)",
        "Add line 205 and line 405, and enter the result on line 113 B.",
        "gst.line_205",
        "gst.line_405",
    )
    total(
        "gst.line_113c",
        "113 C",
        "Balance (line 113 A plus line 113 B)",
        "Add line 113 A and line 113 B, and enter the result on line 113 C.",
        "gst.line_113a",
        "gst.line_113b",
    )

    @rules.rule(
        "gst.line_114",
        "Refund claimed",
        sources=[
            instr(
                "114",
                "If the amount on line 113 C is negative, enter this amount on line 114 to claim "
                "your refund.",
            ),
            instr(
                "114", "if an amount of $2 or less is owed to you, the amount will not be refunded."
            ),
        ],
        note="Shown as a positive amount. The CRA applies the $2 rule when it processes the "
        "return, so the amount is shown in full.",
    )
    def line_114(ctx: Context) -> Decimal:
        return max(-ctx.amount("gst.line_113c"), Decimal(0))

    @rules.rule(
        "gst.line_115",
        "Payment enclosed (amount owing)",
        sources=[
            instr("115", "If the amount on line 113 C is positive, enter this amount on line 115.")
        ],
    )
    def line_115(ctx: Context) -> Decimal:
        return max(ctx.amount("gst.line_113c"), Decimal(0))
