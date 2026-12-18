# SPDX-License-Identifier: GPL-3.0-or-later
"""Nunavut territorial tax for a corporation whose only permanent establishment is in
Nunavut, and T2 line 760. Sources: docs/research/t2-lines.md, section 6.

- The whole of taxable income is deemed earned in Nunavut (Income Tax Regulations 402(1)).
- "The lower rate applies to the income eligible for the federal small business
  deduction." "The higher rate applies to all other income." (CRA, Dual tax rates.) The
  CRA's one-jurisdiction example uses the least of lines 400, 405, 410 and 428 as the
  amount at the lower rate.
- Each rate is applied for the days it is in effect when it changes during the tax year.
- With no territorial credits, Schedule 5 isn't required and the tax goes on line 760; when
  Schedule 5 is completed, Nunavut tax is its line 260.
"""

from __future__ import annotations

from decimal import Decimal

from taxeroo.engine import Citation, Context, RuleSet
from taxeroo.t2.sources import t4012

_CRA = "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/"
_PT = _CRA + "provincial-territorial-corporation-tax/"


def _cra(page: str, title: str, date: str, quote: str) -> Citation:
    return Citation(title, f"modified {date}", "page text", _PT + page, quote)


NUNAVUT_PAGE = "nunavut-territorial-corporation-tax.html"
DUAL_RATES = _cra(
    "dual-tax-rates.html",
    "CRA, Dual tax rates",
    "2026-10-28",
    "The lower rate applies to the income eligible for the federal small business deduction.",
)
EXAMPLE_1 = _cra(
    "dual-tax-rates-example-1.html",
    "CRA, Dual tax rates – Example 1",
    "2026-10-28",
    "least of lines 400, 405, 410, and 428 in the federal small business deduction calculation",
)
PRORATION = Citation(
    "CRA, Corporation tax rates",
    "modified 2026-10-21",
    "page text",
    _CRA + "corporation-tax-rates.html",
    "If the rate changes during the tax year, you have to base your calculation on the "
    "number of days in the year that each rate is in effect.",
)


def _require_nunavut(ctx: Context) -> None:
    jurisdiction = ctx.input("corporation.jurisdiction")
    if jurisdiction != "NU":
        ctx.unsupported(f"territorial or provincial tax for {jurisdiction} isn't supported yet")


def register(rules: RuleSet) -> None:
    @rules.rule(
        "nu.lower_rate_income",
        "Taxable income earned in Nunavut that is eligible for the federal SBD",
        sources=[DUAL_RATES, EXAMPLE_1],
        basis="inferred",
        note="The whole of taxable income is deemed earned in Nunavut (Regulations 402(1)), "
        "so all of the federal SBD amount is Nunavut's. Checks that Nunavut's business "
        "limit equals the federal one.",
    )
    def lower_rate_income(ctx: Context) -> Decimal:
        _require_nunavut(ctx)
        if ctx.parameter("ca-nu/business_limit") != ctx.parameter("ca/business_limit"):
            ctx.unsupported("Nunavut's business limit differs from the federal one")
        return ctx.amount("t2.sbd_base")

    @rules.rule(
        "nu.higher_rate_income",
        "Other taxable income earned in Nunavut",
        sources=[
            _cra(
                "dual-tax-rates.html",
                "CRA, Dual tax rates",
                "2026-10-28",
                "The higher rate applies to all other income.",
            ),
            EXAMPLE_1,
        ],
    )
    def higher_rate_income(ctx: Context) -> Decimal:
        taxable, lower = ctx.amounts("t2.line_360", "nu.lower_rate_income")
        return taxable - lower

    @rules.rule(
        "nu.tax_at_lower_rate",
        "Nunavut tax at the lower rate",
        sources=[
            _cra(
                NUNAVUT_PAGE,
                "CRA, Nunavut – Territorial corporation tax",
                "2026-10-28",
                "The lower rate of Nunavut income tax is 3%.",
            ),
            PRORATION,
        ],
    )
    def tax_at_lower_rate(ctx: Context) -> Decimal:
        return ctx.prorated("ca-nu/lower_rate", ctx.amount("nu.lower_rate_income"))

    @rules.rule(
        "nu.tax_at_higher_rate",
        "Nunavut tax at the higher rate",
        sources=[
            _cra(
                NUNAVUT_PAGE,
                "CRA, Nunavut – Territorial corporation tax",
                "2026-10-28",
                "The higher rate of Nunavut income tax is 12%.",
            ),
            PRORATION,
        ],
    )
    def tax_at_higher_rate(ctx: Context) -> Decimal:
        return ctx.prorated("ca-nu/higher_rate", ctx.amount("nu.higher_rate_income"))

    @rules.rule(
        "nu.tax",
        "Nunavut tax before credits (Schedule 5, line 260)",
        sources=[
            _cra(
                NUNAVUT_PAGE,
                "CRA, Nunavut – Territorial corporation tax",
                "2026-10-28",
                "On line 260 of Schedule 5",
            ),
            t4012(8, "Nunavut", "On line 260 of Schedule 5, enter the amount of tax calculated."),
        ],
    )
    def tax(ctx: Context) -> Decimal:
        return sum(ctx.amounts("nu.tax_at_lower_rate", "nu.tax_at_higher_rate"), Decimal(0))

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
        ],
        note="No Nunavut credits are claimed in the MVP profile, so Schedule 5 isn't "
        "required and the tax goes on line 760 directly (T4012 chapter 8, confirmed word for "
        'word: "If your provincial or territorial jurisdiction is not Quebec or Alberta, and '
        'you do not need to complete Schedule 5,").',
    )
    def line_760(ctx: Context) -> Decimal:
        return ctx.amount("nu.tax")
