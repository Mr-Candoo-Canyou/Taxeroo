# SPDX-License-Identifier: GPL-3.0-or-later
"""Provincial or territorial tax at a lower and a higher rate, for a corporation whose only
permanent establishment is in Nunavut, the Northwest Territories, Yukon, British Columbia,
Manitoba, New Brunswick, Newfoundland and Labrador, Prince Edward Island, Nova Scotia or
Saskatchewan. Sources: docs/research/t2-lines.md,
section 6. T2 line 760 is in ``jurisdictions``.

- The whole of taxable income is deemed earned in the jurisdiction (Income Tax Regulations
  402(1)).
- "The lower rate applies to the income eligible for the federal small business
  deduction." "The higher rate applies to all other income." (CRA, Dual tax rates.) The
  CRA's one-jurisdiction example uses the least of lines 400, 405, 410 and 428 as the
  amount at the lower rate.
- Each rate is applied for the days it is in effect when it changes during the tax year.
- With no provincial or territorial credits, Schedule 5 isn't required and the tax goes on
  line 760; when Schedule 5 is completed, the tax is on its line for the jurisdiction.

These jurisdictions have the same structure and the federal $500,000 business limit, so
each is a :class:`Territory` (the name predates the provinces) and gets the same rules
under its own prefix (``nu.``, ``bc.`` and so on). Yukon's business carbon price rebate
"no longer applies to tax years ending after March 31, 2025" (CRA Yukon pages), so its
remaining credits (manufacturing and processing profits, research and development) are as
specialized as the provinces'. Prince Edward Island, Nova Scotia and Saskatchewan have
business limits above the federal one: their lower rate applies up to their own limit
(``own_limit``). Ontario has its own module.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from taxeroo.engine import Citation, Context, RuleSet, shorter_than_51_weeks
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
    #: The province's own business limit (its CRA page) when it differs from the federal
    #: one; the lower rate then applies up to that limit instead of the federal SBD amount.
    own_limit: Citation | None = None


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
LIMIT_BY_DAYS = _cra(
    "prince-edward-island-provincial-corporation-tax.html",
    "CRA, Prince Edward Island – Provincial corporation tax",
    "2026-10-28",
    "If the rate or the business limit changes during the tax year, you have to base your "
    "calculation on the number of days in the year that each rate or business limit is in "
    "effect.",
)


def _province(
    code: str,
    name: str,
    page: str,
    line: str,
    lower: str,
    higher: str,
    own_limit: str | None = None,
) -> Territory:
    """A province from its CRA page (all modified 2026-10-28)."""
    title = f"CRA, {name} – Provincial corporation tax"
    return Territory(
        code,
        name,
        code.lower(),
        f"ca-{code.lower()}",
        line,
        _cra(page, title, "2026-10-28", lower),
        _cra(page, title, "2026-10-28", higher),
        (
            _cra(
                page,
                title,
                "2026-10-28",
                f"On line {line} of Schedule 5, Tax Calculation Supplementary – Corporations, "
                "enter the amount of tax calculated.",
            ),
        ),
        _cra(page, title, "2026-10-28", own_limit) if own_limit else None,
    )


BRITISH_COLUMBIA = _province(
    "BC",
    "British Columbia",
    "british-columbia-provincial-corporation-tax.html",
    "240",
    "The lower rate of British Columbia income tax is 2%.",
    "The higher rate of British Columbia income tax is 12%.",
)
MANITOBA = _province(
    "MB",
    "Manitoba",
    "manitoba-provincial-corporation-tax.html",
    "230",
    "The lower rate of Manitoba income tax is 0%.",
    "The higher rate of Manitoba income tax is 12%.",
)
NEW_BRUNSWICK = _province(
    "NB",
    "New Brunswick",
    "new-brunswick-provincial-corporation-tax.html",
    "225",
    "The lower rate of New Brunswick corporation income tax is 2.5%.",
    "The higher rate of New Brunswick corporation income tax is 14%.",
)
_YT_PAGE = "yukon-territorial-corporation-tax.html"
_YT_TITLE = "CRA, Yukon – Territorial corporation tax"
YUKON = Territory(
    "YT",
    "Yukon",
    "yt",
    "ca-yt",
    "245",
    _cra(_YT_PAGE, _YT_TITLE, "2026-10-28", "The lower rate of Yukon income tax is 0%."),
    _cra(
        _YT_PAGE,
        _YT_TITLE,
        "2026-10-28",
        "The higher rate of tax is 12%. The higher rate applies to taxable income earned in the "
        "Yukon that does not qualify for the small business deduction.",
    ),
    (
        _cra(
            _YT_PAGE,
            _YT_TITLE,
            "2026-10-28",
            "On line 245 of Schedule 5, Tax Calculation Supplementary – Corporations, enter the "
            "amount of tax calculated.",
        ),
    ),
)
PRINCE_EDWARD_ISLAND = _province(
    "PE",
    "Prince Edward Island",
    "prince-edward-island-provincial-corporation-tax.html",
    "210",
    "The lower rate of Prince Edward Island income tax is 1%.",
    "The higher rate of income tax is 15% since July 1, 2025. It was previously 16%.",
    "The income eligible for the lower rate is determined using the $600,000 Prince Edward "
    "Island business limit. Before July 1, 2025, the limit was $500,000.",
)
NOVA_SCOTIA = _province(
    "NS",
    "Nova Scotia",
    "nova-scotia-provincial-corporation-tax.html",
    "215",
    "The lower rate of Nova Scotia income tax is 1.5% since April 1, 2025. It was previously 2.5%.",
    "The higher rate of Nova Scotia income tax is 14%. The rate applies to taxable income "
    "earned in Nova Scotia that does not qualify for the lower rate.",
    "The income eligible for the lower rate is determined using the $700,000 Nova Scotia "
    "business limit. Before April 1, 2025, the limit was $500,000.",
)
SASKATCHEWAN = _province(
    "SK",
    "Saskatchewan",
    "saskatchewan-provincial-corporation-tax.html",
    "235",
    "The lower rate of Saskatchewan income tax is 1%.",
    "The higher rate of Saskatchewan income tax is 12%. This rate applies to all income not "
    "eligible for the lower rate.",
    "Income eligible for this lower rate is determined using the Saskatchewan business limit "
    "of $600,000.",
)
_NL_PAGE = "newfoundland-labrador-provincial-corporation-tax.html"
_NL_TITLE = "CRA, Newfoundland and Labrador – Provincial corporation tax"
NEWFOUNDLAND_AND_LABRADOR = Territory(
    "NL",
    "Newfoundland and Labrador",
    "nl",
    "ca-nl",
    "200",
    _cra(
        _NL_PAGE,
        _NL_TITLE,
        "2026-10-28",
        "This lower rate applies to taxable income earned in Newfoundland and Labrador that "
        "qualifies for the federal small business deduction.",
    ),
    _cra(
        _NL_PAGE,
        _NL_TITLE,
        "2026-10-28",
        "This higher rate applies to taxable income earned in Newfoundland and Labrador that "
        "does not qualify for the federal small business deduction.",
    ),
    (
        _cra(
            _NL_PAGE,
            _NL_TITLE,
            "2026-10-28",
            "On line 200 and/or 205 of Schedule 5, Tax Calculation Supplementary – "
            "Corporations, enter the amount of tax calculated.",
        ),
    ),
)
TERRITORIES = {
    t.code: t
    for t in (
        NUNAVUT,
        NORTHWEST_TERRITORIES,
        YUKON,
        BRITISH_COLUMBIA,
        MANITOBA,
        NEW_BRUNSWICK,
        NEWFOUNDLAND_AND_LABRADOR,
        PRINCE_EDWARD_ISLAND,
        NOVA_SCOTIA,
        SASKATCHEWAN,
    )
}


def lines(territory: Territory) -> tuple[tuple[str, str], ...]:
    """The territory's lines, in worksheet order, as (rule, line label)."""
    p = territory.prefix
    limit = ((f"{p}.business_limit", "—"),) if territory.own_limit else ()
    return (
        *limit,
        (f"{p}.lower_rate_income", "—"),
        (f"{p}.tax_at_lower_rate", "—"),
        (f"{p}.higher_rate_income", "—"),
        (f"{p}.tax_at_higher_rate", "—"),
        (f"{p}.tax", f"Sch. 5, {territory.schedule5_line}"),
    )


def register(rules: RuleSet) -> None:
    for territory in TERRITORIES.values():
        _register(rules, territory)


def _register(rules: RuleSet, t: Territory) -> None:
    p = t.prefix
    place = t.name[0].upper() + t.name[1:]

    def require(ctx: Context) -> None:
        jurisdiction = ctx.input("corporation.jurisdiction")
        if jurisdiction != t.code:
            ctx.unsupported(f"{place} tax doesn't apply: the jurisdiction is {jurisdiction}")

    if t.own_limit is None:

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

    else:

        @rules.rule(
            f"{p}.business_limit",
            f"{place} business limit for the year",
            sources=[t.own_limit, LIMIT_BY_DAYS],
            basis="inferred",
            note="Each limit for the days it was in effect, as the CRA's page says, then "
            "prorated by days ÷ 365 for a year shorter than 51 weeks, as the federal limit "
            "on line 410 is (inferred: the province's own Act wasn't read). Reductions for "
            "taxable capital or passive income and sharing with associated corporations "
            "are outside the profile (status answers).",
        )
        def business_limit(ctx: Context) -> Decimal:
            require(ctx)
            if ctx.input("status.associated_or_related") is not False:
                ctx.unsupported("an associated corporation shares its business limit")
            limit = ctx.prorated(f"{t.data}/business_limit", Decimal(1))
            if shorter_than_51_weeks(ctx.tax_year):
                return limit * Decimal(ctx.tax_year.days) / Decimal(365)
            return limit

        @rules.rule(
            f"{p}.lower_rate_income",
            f"Taxable income earned in {t.name} that is eligible for the lower rate",
            sources=[t.own_limit, DUAL_RATES, t.lower],
            basis="inferred",
            note=f"The least of T2 lines 400 and 405 and {t.name}'s business limit: the "
            "federal SBD amount, but with the province's larger limit in place of lines 410 "
            f"and 428. The whole of taxable income is deemed earned in {t.name} "
            "(Regulations 402(1)).",
        )
        def lower_rate_income(ctx: Context) -> Decimal:
            require(ctx)
            return min(ctx.amounts("t2.line_400", "t2.line_405", f"{p}.business_limit"))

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
