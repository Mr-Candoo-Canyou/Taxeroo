# SPDX-License-Identifier: GPL-3.0-or-later
"""T5 slip boxes 10, 11, 12, 24, 25 and 26 for each slip, and the T5 Summary's totals.
Source: T4015(E) Rev. 26, T5 Guide – Return of Investment Income 2026 (docs/research/t5.md).

Facts the rules read (``taxeroo.t5.prepare`` builds them): ``slip_<n>.recipient_type``,
``slip_<n>.other_dividends``, ``slip_<n>.eligible_dividends`` and ``slips.count``.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from taxeroo.engine import Citation, Context, RuleSet
from taxeroo.t5.inputs import FIRST_YEAR, RECIPIENT_TYPES

T4015_URL = (
    "https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4015/"
    "t5-guide-return-investment-income.html"
)
#: Rules that round a computed box to the cent say so in their note, and are "inferred".
ROUNDING = (
    "Rounded to the cent, halves up: the guide gives the percentage but no rounding rule, "
    "and the slip's boxes are in dollars and cents."
)


def t4015(locator: str, quote: str) -> Citation:
    return Citation(
        "CRA, T4015 T5 Guide – Return of Investment Income 2026",
        "T4015(E) Rev. 26",
        locator,
        T4015_URL,
        quote,
    )


INDIVIDUALS_ONLY = {
    box: t4015(
        f"Chapter 4, Box {box}",
        f"Complete box {box} only for individuals resident in Canada (other than a trust that "
        "is a registered charity).",
    )
    for box in ("11", "25", "26")
}
#: The guide's box 12 section says it only for corporations (below); box 12 follows box 11.
NOT_FOR_CORPORATIONS = {
    "11": t4015(
        "Chapter 4, Box 11",
        "Do not enter an amount in box 11 if the dividends entered in box 10 are paid to a "
        "corporation.",
    ),
    "12": t4015(
        "Chapter 4, Box 12",
        "Do not enter an amount in box 12 if the dividends entered in box 10 are paid to a "
        "corporation.",
    ),
    "25": t4015(
        "Chapter 4, Box 25",
        "Do not enter an amount in box 25 if the dividends entered in box 24 are paid to a "
        "corporation.",
    ),
    "26": t4015(
        "Chapter 4, Box 26",
        "Do not enter an amount in box 26 if the dividends entered in box 24 are paid to a "
        "corporation.",
    ),
}
SUMMARY_LINES = {
    "10": "Actual amount of dividends other than eligible dividends",
    "11": "Taxable amount of dividends other than eligible dividends",
    "12": "Dividend tax credit for dividends other than eligible dividends",
    "24": "Actual amount of eligible dividends",
    "25": "Taxable amount of eligible dividends",
    "26": "Dividend tax credit for eligible dividends",
}


def cents(amount: Decimal) -> Decimal:
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _money(ctx: Context, key: str) -> Decimal:
    value = ctx.input(key)
    if not isinstance(value, Decimal):
        raise TypeError(f"{key} must be a Decimal")
    return value


def _for_individuals(ctx: Context, n: int, box: str) -> None:
    """Stop unless the slip's recipient gets the gross-up and credit boxes."""
    kind = ctx.input(f"slip_{n}.recipient_type")
    if kind in (1, 2):
        return
    if kind == 4:
        ctx.unsupported(
            f"box {box} is only for individuals resident in Canada (other than a trust that is "
            "a registered charity); recipient type 4 covers trusts, clubs, associations and "
            "partnerships, and Taxeroo doesn't tell them apart yet"
        )
    who = RECIPIENT_TYPES.get(kind, "this recipient") if isinstance(kind, int) else "?"
    ctx.not_applicable(f"box {box} is only for individuals resident in Canada, not {who}")


def _researched_year(ctx: Context) -> None:
    if ctx.tax_year.start.year < FIRST_YEAR:
        ctx.unsupported(f"rates for dividends paid before {FIRST_YEAR} weren't researched")


def ruleset(slips: int) -> RuleSet:
    """Every T5 rule for ``slips`` slips, numbered from 1."""
    rules = RuleSet()
    for n in range(1, slips + 1):
        register_slip(rules, n)
    register_summary(rules, slips)
    return rules


def register_slip(rules: RuleSet, n: int) -> None:
    p = f"t5.slip_{n}"

    @rules.rule(
        f"{p}.box_10",
        "Actual amount of dividends other than eligible dividends",
        sources=[
            t4015(
                "Chapter 4, Box 10",
                "Enter the actual amount of dividends other than eligible dividends, or the "
                "amount we deem to be dividends other than eligible dividends",
            )
        ],
        note="From t5.toml: other_dividends.",
    )
    def box_10(ctx: Context) -> Decimal:
        return _money(ctx, f"slip_{n}.other_dividends")

    @rules.rule(
        f"{p}.box_11",
        "Taxable amount of dividends other than eligible dividends",
        sources=[
            t4015(
                "Chapter 4, Box 11",
                "Enter in box 11 the total of the amount from box 10 plus the taxable gross-up "
                "amount.",
            ),
            INDIVIDUALS_ONLY["11"],
            NOT_FOR_CORPORATIONS["11"],
        ],
        basis="inferred",
        note=ROUNDING,
    )
    def box_11(ctx: Context) -> Decimal:
        _for_individuals(ctx, n, "11")
        _researched_year(ctx)
        actual = ctx.amount(f"{p}.box_10")
        return cents(actual + actual * ctx.parameter("ca/non_eligible_dividend_gross_up_rate"))

    @rules.rule(
        f"{p}.box_12",
        "Dividend tax credit for dividends other than eligible dividends",
        sources=[
            t4015(
                "Chapter 4, Box 12",
                "the amount you enter in box 12 is 9/13 of the taxable gross-up amount, or "
                "9.0301% of the amount you entered in box 11.",
            ),
            NOT_FOR_CORPORATIONS["12"],
        ],
        basis="inferred",
        note=f"Box 12 is left blank whenever box 11 is. {ROUNDING}",
    )
    def box_12(ctx: Context) -> Decimal:
        _for_individuals(ctx, n, "12")
        _researched_year(ctx)
        taxable = ctx.amount(f"{p}.box_11")
        return cents(taxable * ctx.parameter("ca/non_eligible_dividend_tax_credit_rate"))

    @rules.rule(
        f"{p}.box_24",
        "Actual amount of eligible dividends",
        sources=[
            t4015(
                "Chapter 4, Box 24",
                "Enter the actual amount of eligible dividends, or the amount we deem to be "
                "eligible dividends.",
            )
        ],
        note="From t5.toml: eligible_dividends.",
    )
    def box_24(ctx: Context) -> Decimal:
        return _money(ctx, f"slip_{n}.eligible_dividends")

    @rules.rule(
        f"{p}.box_25",
        "Taxable amount of eligible dividends",
        sources=[
            t4015(
                "Chapter 4, Box 25",
                "The taxable gross-up amount is equal to 38% of the amount of dividends "
                "reported in box 24",
            ),
            INDIVIDUALS_ONLY["25"],
            NOT_FOR_CORPORATIONS["25"],
        ],
        basis="inferred",
        note="Box 24 plus the gross-up, as box 11 is box 10 plus its gross-up: the guide's box "
        f"25 sentence giving the total wasn't read verbatim. {ROUNDING}",
    )
    def box_25(ctx: Context) -> Decimal:
        _for_individuals(ctx, n, "25")
        _researched_year(ctx)
        actual = ctx.amount(f"{p}.box_24")
        return cents(actual + actual * ctx.parameter("ca/eligible_dividend_gross_up_rate"))

    @rules.rule(
        f"{p}.box_26",
        "Dividend tax credit for eligible dividends",
        sources=[
            t4015(
                "Chapter 4, Box 26",
                "the amount you enter is 15.0198% of the amount entered in box 25 or 6/11 of "
                "the taxable gross-up amount",
            ),
            INDIVIDUALS_ONLY["26"],
            NOT_FOR_CORPORATIONS["26"],
        ],
        basis="inferred",
        note=ROUNDING,
    )
    def box_26(ctx: Context) -> Decimal:
        _for_individuals(ctx, n, "26")
        _researched_year(ctx)
        taxable = ctx.amount(f"{p}.box_25")
        return cents(taxable * ctx.parameter("ca/eligible_dividend_tax_credit_rate"))


def register_summary(rules: RuleSet, slips: int) -> None:
    for box, description in SUMMARY_LINES.items():
        _total(rules, box, description, slips)

    @rules.rule(
        "t5.line_31",
        "Total number of T5 slips filed",
        sources=[
            t4015(
                "Chapter 5, Line 31",
                "Enter the total number of T5 slips you are filing with the T5 Summary.",
            )
        ],
        note="Every slip in t5.toml.",
    )
    def line_31(ctx: Context) -> Decimal:
        return _money(ctx, "slips.count")


def _total(rules: RuleSet, box: str, description: str, slips: int) -> None:
    @rules.rule(
        f"t5.line_{box}",
        description,
        sources=[
            t4015(f"Chapter 5, Line {box}", f"Enter the total from box {box} on all T5 slips.")
        ],
        note="A box left blank counts as nil.",
    )
    def formula(ctx: Context) -> Decimal:
        return sum(
            (ctx.amount_or_zero(f"t5.slip_{n}.box_{box}") for n in range(1, slips + 1)),
            Decimal(0),
        )
