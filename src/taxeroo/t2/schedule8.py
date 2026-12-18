# SPDX-License-Identifier: GPL-3.0-or-later
"""Schedule 8, Capital Cost Allowance, for the ordinary declining-balance Classes 8 and 10,
and the totals Schedule 1 uses (lines 107, 403 and 404). Sources: docs/research/t2-lines.md,
section 8.

Per class (Schedule 8 columns, from the 2025 T4012's examples):

- column 10 = column 2 (opening UCC) + column 3 (additions available for use in the year)
  − column 9 (proceeds of disposition); columns 6 to 8 (adjustments, assistance) are nil here;
- column 17 = 0.5 × (column 3 − column 4 − column 5 − column 9), or 0 if negative: the
  half-year rule on additions that are neither AIIP nor RIIP;
- columns 15 and 16 = the first-year enhancements A × B and A.1 × B.1 of Regulation
  1100(2), "A(B) + A.1(B.1) − 0.5(C)", version from 2026-03-26;
- column 21 = (column 10 + 15 + 16 − 17) × the class rate "or a lower amount", prorated by
  days ÷ 365 for a tax year of less than 12 months (Regulation 1100(3));
- a negative column 10 is recaptured (column 19), and a positive one is a terminal loss
  (column 20) when no property of the class is left.

Not supported yet (Unsupported): other classes; dispositions larger than the year's other
additions when there are AIIP or RIIP additions (how the excess reduces B and B.1 isn't
settled in the text read); adjustments, assistance and transfers (columns 6 to 8).

Regulation 1100(2.2) (version from 2026-03-26): property acquired "from a person with whom the
taxpayer was not dealing at arm's length" (paragraph (e)) that the seller owned continuously,
as depreciable property, from "a day that was at least 364 days before the end of the
taxation year" of the buyer in which it was acquired, or from November 12, 1981 (paragraph
(f)), adds "no amount ... for F" (paragraph (h)): it is outside the half-year rule. Not
handled: paragraph (a) (reorganizations), paragraph (g) (the seller's own allowance was
already under these rules), and 1100(2.3) (no amount in G when this corporation is the
seller in such a transfer).
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from taxeroo.engine import Citation, Context, RuleSet, TaxYear, less_than_12_months
from taxeroo.inputs import Addition, CcaClass
from taxeroo.t2.sources import sch1, t4012

SUPPORTED_CLASSES = ("8", "10")
HALF = Decimal("0.5")

REG_1100 = Citation(
    "Income Tax Regulations, section 1100",
    "version from 2026-03-26 to 2026-06-17 (a newer version exists and hasn't been read)",
    "subsection 1100(2)",
    "https://laws-lois.justice.gc.ca/eng/regulations/c.r.c.%2C_c._945/section-1100-20260326.html",
    "A(B) + A.1(B.1) − 0.5(C)",
)
REG_1100_3 = Citation(
    "Income Tax Regulations, section 1100",
    "version from 2026-03-26 to 2026-06-17",
    "subsection 1100(3)",
    REG_1100.url,
    "shall not exceed that proportion of the maximum amount otherwise allowable",
)
REG_1100_2_2 = Citation(
    "Income Tax Regulations, section 1100",
    "version from 2026-03-26 to 2026-06-17",
    "subsection 1100(2.2), paragraphs (e), (f) and (h)",
    REG_1100.url,
    "a day that was at least 364 days before the end of the taxation year",
)
AII_PAGE = Citation(
    "CRA, Accelerated investment incentive",
    "modified 2025-07-21",
    "Summary",
    "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/"
    "sole-proprietorships-partnerships/report-business-income-expenses/"
    "claiming-capital-cost-allowance/accelerated-investment-incentive.html",
    "You must acquire the eligible property after November 20, 2018, and it must be available "
    "for use before 2028",
)
FINANCE_2025 = Citation(
    "Department of Finance, Explanatory Notes Relating to the Income Tax Act and Other Legislation",
    "2025-11-25 (draft legislation; the 2026-03-26 Regulations include the RIIP factors)",
    "Regulations 1104(4.01)",
    "https://fin.canada.ca/drleg-apl/2025/nwmm-amvm-1-n-2-1125-eng.html",
    "a property must be acquired by a taxpayer after 2024, become available for use before 2034",
)

Kind = Literal["aiip", "riip", "other"]


def incentive_kind(acquired: dt.date, available: dt.date, conditions_met: bool) -> Kind:
    """Accelerated (AIIP) or reaccelerated (RIIP) investment incentive property, or neither.

    AIIP: acquired after November 20, 2018 and before 2025, available for use before 2028.
    RIIP: acquired after 2024, available for use before 2034. Both also require the
    conditions the user confirms (not previously owned by the taxpayer or a non-arm's-length
    person, and not acquired by a rollover).
    """
    if not conditions_met:
        return "other"
    if dt.date(2018, 11, 21) <= acquired <= dt.date(2024, 12, 31) and available.year < 2028:
        return "aiip"
    if acquired >= dt.date(2025, 1, 1) and available.year < 2034:
        return "riip"
    return "other"


def half_year_exempt(add: Addition, year: TaxYear) -> bool:
    """Regulation 1100(2.2)(e), (f) and (h): a non-arm's-length acquisition from a seller who
    had owned the property continuously since at least 364 days before the end of the
    buyer's tax year (or since November 12, 1981) is left out of F, the half-year base."""
    if not add.from_non_arms_length or add.seller_owned_since is None:
        return False
    start_needed = year.end - dt.timedelta(days=364)
    return add.seller_owned_since <= max(start_needed, dt.date(1981, 11, 12))


def factor(kind: Kind, available: dt.date) -> Decimal:
    """Regulation 1100(2), general case (paragraph (a)) of factors A and A.1: AIIP "1/2, for
    property that became available for use by the taxpayer before 2024" and "nil" after
    2023; RIIP "1/2, for property that became available for use by the taxpayer before 2030"
    and "nil" after 2029."""
    if kind == "aiip":
        return HALF if available.year < 2024 else Decimal(0)
    if kind == "riip":
        return HALF if available.year < 2030 else Decimal(0)
    return Decimal(0)


@dataclass(frozen=True)
class ClassResult:
    """One Schedule 8 row, by column number."""

    number: str
    columns: dict[str, Decimal]
    note: str


class NotSupported(ValueError):
    pass


def compute_class(
    cca: CcaClass, rate: Decimal, year: TaxYear, *, factor_for: Callable[..., Decimal] = factor
) -> ClassResult:
    """Schedule 8 columns for one declining-balance class."""
    by_kind: dict[Kind, Decimal] = {"aiip": Decimal(0), "riip": Decimal(0), "other": Decimal(0)}
    enhanced = {"aiip": Decimal(0), "riip": Decimal(0)}
    exempt = Decimal(0)
    for add in cca.additions:
        kind = incentive_kind(add.acquired, add.available_for_use, add.incentive_conditions_met)
        by_kind[kind] += add.cost
        if kind == "other" and half_year_exempt(add, year):
            exempt += add.cost
        if kind != "other":
            enhanced[kind] += factor_for(kind, add.available_for_use) * add.cost
    col2 = cca.opening_ucc
    col3 = sum((a.cost for a in cca.additions), Decimal(0))
    col4, col5 = by_kind["aiip"], by_kind["riip"]
    col9 = sum((d.proceeds for d in cca.dispositions), Decimal(0))
    if col9 > by_kind["other"] and (col4 or col5):
        raise NotSupported(
            f"class {cca.number}: dispositions exceed the year's other additions while there "
            "are AIIP or RIIP additions; that netting isn't supported yet"
        )
    col10 = col2 + col3 - col9
    col15, col16 = enhanced["aiip"], enhanced["riip"]
    # Column 17's base is F − G of Regulation 1100(2); property under 1100(2.2) adds nothing
    # to F, so it is left out here.
    col17 = max(HALF * (col3 - col4 - col5 - exempt - col9), Decimal(0))
    zero = Decimal(0)
    columns = {"2": col2, "3": col3, "4": col4, "5": col5, "9": col9, "10": col10}
    columns |= {"15": col15, "16": col16, "17": col17, "18": rate}
    if col10 < 0:
        columns |= {"19": -col10, "20": zero, "21": zero, "22": zero}
        return ClassResult(cca.number, columns, "Recapture: column 10 is negative.")
    if not cca.property_remaining and col10 > 0:
        columns |= {"19": zero, "20": col10, "21": zero, "22": zero}
        return ClassResult(cca.number, columns, "Terminal loss: no property left in the class.")
    maximum = (col10 + col15 + col16 - col17) * rate
    note = "Maximum CCA claimed."
    if exempt:
        note += f" {exempt} of additions is outside the half-year rule (Regulations 1100(2.2))."
    if less_than_12_months(year):
        maximum = maximum * Decimal(year.days) / Decimal(365)
        note = f"Maximum prorated for a short tax year: × {year.days} / 365."
    claimed = maximum
    if cca.claim is not None:
        if cca.claim > maximum:
            raise NotSupported(
                f"class {cca.number}: the claim {cca.claim} is more than the maximum {maximum}"
            )
        claimed = cca.claim
        note = "Lower amount claimed, as entered."
    columns |= {"19": zero, "20": zero, "21": claimed, "22": col10 - claimed}
    return ClassResult(cca.number, columns, note)


def compute_all(
    classes: tuple[CcaClass, ...], rates: Mapping[str, Decimal], year: TaxYear
) -> tuple[ClassResult, ...]:
    results = []
    for cca in classes:
        if cca.number not in SUPPORTED_CLASSES:
            raise NotSupported(f"CCA class {cca.number} isn't supported yet (only 8 and 10)")
        results.append(compute_class(cca, rates[cca.number], year))
    return tuple(results)


SCH8_COLUMNS = Citation(
    "T4012 T2 Corporation – Income Tax Guide",
    "2025 guide, T4012(E) Rev. 25, modified 2026-05-28",
    "Chapter 3, Schedule 8 examples",
    "https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/"
    "t2-corporation-income-tax-guide-chapter-3-page-3-t2-return.html",
    "CCA (for declining balance method, the result of column 10 plus column 15 plus column 16 "
    "minus column 17, multiplied by column 18, or a lower amount)",
)


def _results(ctx: Context) -> tuple[ClassResult, ...]:
    classes = ctx.input("schedule8.classes")
    if not isinstance(classes, tuple):
        raise TypeError("schedule8.classes must be a tuple of CcaClass")
    rates = {n: ctx.parameter(f"ca/cca_rate_class_{n}") for n in SUPPORTED_CLASSES}
    try:
        return compute_all(classes, rates, ctx.tax_year)
    except NotSupported as e:
        ctx.unsupported(str(e))


def _total(column: str) -> Callable[[Context], Decimal]:
    def compute(ctx: Context) -> Decimal:
        return sum((r.columns[column] for r in _results(ctx)), Decimal(0))

    return compute


def register(rules: RuleSet) -> None:
    @rules.rule(
        "sch8.cca",
        "Total capital cost allowance (Schedule 8, column 21 total)",
        sources=[SCH8_COLUMNS, REG_1100, REG_1100_3, REG_1100_2_2, AII_PAGE, FINANCE_2025],
        basis="inferred",
        note="Columns 15 and 16 are taken as A × B and A.1 × B.1 of Regulation 1100(2), with B "
        "and B.1 the year's AIIP and RIIP additions (the T4012 examples agree; the column "
        "headings weren't read word for word).",
    )
    def total_cca(ctx: Context) -> Decimal:
        return _total("21")(ctx)

    @rules.rule(
        "sch8.recapture",
        "Total recapture of CCA (Schedule 8, column 19 total)",
        sources=[
            t4012(3, "Schedule 8 examples", "Recapture of CCA"),
            sch1("line 107", "Recapture of capital cost allowance from Schedule 8"),
        ],
        basis="inferred",
        note="A class's recapture is its negative column 10 (T4012 chapter 3, read in summary).",
    )
    def total_recapture(ctx: Context) -> Decimal:
        return _total("19")(ctx)

    @rules.rule(
        "sch8.terminal_loss",
        "Total terminal loss (Schedule 8, column 20 total)",
        sources=[
            t4012(3, "Schedule 8 examples", "Terminal loss"),
            sch1("line 404", "Terminal loss from Schedule 8"),
        ],
        basis="inferred",
        note="A class's positive column 10 when no property of the class is left (T4012 "
        "chapter 3, read in summary).",
    )
    def total_terminal_loss(ctx: Context) -> Decimal:
        return _total("20")(ctx)
