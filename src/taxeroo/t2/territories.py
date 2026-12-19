# SPDX-License-Identifier: GPL-3.0-or-later
"""Territorial tax for a corporation whose only permanent establishment is in Nunavut or
the Northwest Territories, and T2 line 760. Sources: docs/research/t2-lines.md, section 6.

- The whole of taxable income is deemed earned in the territory (Income Tax Regulations
  402(1)).
- "The lower rate applies to the income eligible for the federal small business
  deduction." "The higher rate applies to all other income." (CRA, Dual tax rates.) The
  CRA's one-jurisdiction example uses the least of lines 400, 405, 410 and 428 as the
  amount at the lower rate.
- Each rate is applied for the days it is in effect when it changes during the tax year.
- With no territorial credits, Schedule 5 isn't required and the tax goes on line 760; when
  Schedule 5 is completed, the tax is on its line for the territory (260 for Nunavut, 250
  for the Northwest Territories).

Both territories have the same structure, so each is a :class:`Territory` and gets the same
rules under its own prefix (``nu.``, ``nt.``). Yukon has the same two rates but more
credits (manufacturing and processing, research and development, the business carbon price
rebate), so it isn't included yet.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from taxeroo.engine import Citation, Context, RuleSet
from taxeroo.t2.sources import t4012

_CRA = "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/"
_PT = _CRA + "provincial-territorial-corporation-tax/"


def _cra(page: str, title: str, date: str, quote: str) -> Citation:
    return Citation(title, f"modified {date}", "page text", _PT + page, quote)


DUAL_RATES = _cra(
    "dual-tax-rates.html",
    "CRA, Dual tax rates",
    "2026-10-28",
    "The lower rate applies to the income eligible for the federal small business deduction.",
)
DUAL_RATES_HIGHER = _cra(
    "dual-tax-rates.html",
    "CRA, Dual tax rates",
    "2026-10-28",
    "The higher rate applies to all other income.",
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


@dataclass(frozen=True)
class Territory:
    code: str  # line 750
    name: str
    prefix: str  # rule names: "<prefix>.tax" and so on
    data: str  # parameter folder, e.g. "ca-nu"
    schedule5_line: str
    lower: Citation  # the lower rate, as the CRA states it
    higher: Citation
    reporting: tuple[Citation, ...]  # where the tax goes on Schedule 5


def _page(territory: str, page: str, date: str, quote: str) -> Citation:
    return _cra(page, f"CRA, {territory} – Territorial corporation tax", date, quote)


_NU_PAGE = "nunavut-territorial-corporation-tax.html"
_NT_PAGE = "northwest-territories-territorial-corporation-tax.html"
NUNAVUT = Territory(
    "NU",
    "Nunavut",
    "nu",
    "ca-nu",
    "260",
    _page("Nunavut", _NU_PAGE, "2026-10-28", "The lower rate of Nunavut income tax is 3%."),
    _page("Nunavut", _NU_PAGE, "2026-10-28", "The higher rate of Nunavut income tax is 12%."),
    (
        _page("Nunavut", _NU_PAGE, "2026-10-28", "On line 260 of Schedule 5"),
        t4012(8, "Nunavut", "On line 260 of Schedule 5, enter the amount of tax calculated."),
    ),
)
NORTHWEST_TERRITORIES = Territory(
    "NT",
    "the Northwest Territories",
    "nt",
    "ca-nt",
    "250",
    _page(
        "Northwest Territories",
        _NT_PAGE,
        "2024-04-16",
        "The lower rate of Northwest Territories income tax is 2%. This lower rate applies to "
        "taxable income earned in the Northwest Territories that qualifies for the federal "
        "small business deduction.",
    ),
    _page(
        "Northwest Territories",
        _NT_PAGE,
        "2024-04-16",
        "The higher rate of the Northwest Territories income tax is 11.5%. This rate applies "
        "to taxable income earned in the Northwest Territories that does not qualify for the "
        "federal small business deduction.",
    ),
    (
        _page(
            "Northwest Territories",
            _NT_PAGE,
            "2024-04-16",
            "On line 250 of Schedule 5, Tax Calculation Supplementary – Corporations, enter "
            "the amount of tax calculated.",
        ),
    ),
)
TERRITORIES = {t.code: t for t in (NUNAVUT, NORTHWEST_TERRITORIES)}


def lines(territory: Territory) -> tuple[tuple[str, str], ...]:
    """The territory's lines, in worksheet order, as (rule, line label)."""
    p = territory.prefix
    return (
        (f"{p}.lower_rate_income", "—"),
        (f"{p}.tax_at_lower_rate", "—"),
        (f"{p}.higher_rate_income", "—"),
        (f"{p}.tax_at_higher_rate", "—"),
        (f"{p}.tax", f"Sch. 5, {territory.schedule5_line}"),
    )


def register(rules: RuleSet) -> None:
    for territory in TERRITORIES.values():
        _register(rules, territory)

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
        note="No territorial credits are claimed in the MVP profile, so Schedule 5 isn't "
        "required and the tax goes on line 760 directly (T4012 chapter 8, confirmed word for "
        'word: "If your provincial or territorial jurisdiction is not Quebec or Alberta, and '
        'you do not need to complete Schedule 5,").',
    )
    def line_760(ctx: Context) -> Decimal:
        jurisdiction = ctx.input("corporation.jurisdiction")
        territory = TERRITORIES.get(str(jurisdiction))
        if territory is None:
            ctx.unsupported(f"territorial or provincial tax for {jurisdiction} isn't supported yet")
        return ctx.amount(f"{territory.prefix}.tax")


def _register(rules: RuleSet, t: Territory) -> None:
    p = t.prefix
    place = t.name[0].upper() + t.name[1:]

    def require(ctx: Context) -> None:
        jurisdiction = ctx.input("corporation.jurisdiction")
        if jurisdiction != t.code:
            ctx.unsupported(f"{place} tax doesn't apply: the jurisdiction is {jurisdiction}")

    @rules.rule(
        f"{p}.lower_rate_income",
        f"Taxable income earned in {t.name} that is eligible for the federal SBD",
        sources=[DUAL_RATES, EXAMPLE_1, t.lower],
        basis="inferred",
        note=f"The whole of taxable income is deemed earned in {t.name} (Regulations "
        f"402(1)), so all of the federal SBD amount is the territory's. Checks that "
        f"{t.name}'s business limit equals the federal one.",
    )
    def lower_rate_income(ctx: Context) -> Decimal:
        require(ctx)
        if ctx.parameter(f"{t.data}/business_limit") != ctx.parameter("ca/business_limit"):
            ctx.unsupported(f"{place}'s business limit differs from the federal one")
        return ctx.amount("t2.sbd_base")

    @rules.rule(
        f"{p}.higher_rate_income",
        f"Other taxable income earned in {t.name}",
        sources=[DUAL_RATES_HIGHER, EXAMPLE_1, t.higher],
    )
    def higher_rate_income(ctx: Context) -> Decimal:
        taxable, lower = ctx.amounts("t2.line_360", f"{p}.lower_rate_income")
        return taxable - lower

    @rules.rule(
        f"{p}.tax_at_lower_rate",
        f"{place} tax at the lower rate",
        sources=[t.lower, PRORATION],
    )
    def tax_at_lower_rate(ctx: Context) -> Decimal:
        return ctx.prorated(f"{t.data}/lower_rate", ctx.amount(f"{p}.lower_rate_income"))

    @rules.rule(
        f"{p}.tax_at_higher_rate",
        f"{place} tax at the higher rate",
        sources=[t.higher, PRORATION],
    )
    def tax_at_higher_rate(ctx: Context) -> Decimal:
        return ctx.prorated(f"{t.data}/higher_rate", ctx.amount(f"{p}.higher_rate_income"))

    @rules.rule(
        f"{p}.tax",
        f"{place} tax before credits (Schedule 5, line {t.schedule5_line})",
        sources=list(t.reporting),
    )
    def tax(ctx: Context) -> Decimal:
        return sum(ctx.amounts(f"{p}.tax_at_lower_rate", f"{p}.tax_at_higher_rate"), Decimal(0))
