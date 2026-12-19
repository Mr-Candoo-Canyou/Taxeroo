# SPDX-License-Identifier: GPL-3.0-or-later
"""Read and validate ``gst-hst.toml``, one GST/HST reporting period (docs/input-format.md,
"gst-hst.toml"). Every problem is reported at once, as for ``return.toml``."""

from __future__ import annotations

import datetime as dt
import re
import tomllib
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from taxeroo.engine import TaxYear
from taxeroo.inputs import JURISDICTIONS, InputError, _Problems

FORMAT_VERSION = 1
METHODS = frozenset({"regular", "quick"})
#: Reporting periods, most frequent first, with the longest period each allows in days.
FREQUENCIES = {"monthly": 31, "quarterly": 92, "annual": 366}
#: Taxable revenue by the rate charged: GST 5% and HST 13%, 14% and 15%.
RATE_KEYS = {
    "gst_5": Decimal("0.05"),
    "hst_13": Decimal("0.13"),
    "hst_14": Decimal("0.14"),
    "hst_15": Decimal("0.15"),
}
REVENUE_KEYS = (*RATE_KEYS, "zero_rated", "exempt", "other")
TAX_KEYS = (
    "collected",
    "input_tax_credits",
    "meals_entertainment_itcs_claimed_in_full",
    "other_additions",
    "other_deductions",
    "instalments",
    "rebates",
    "real_property",
    "self_assessed",
)
#: The quick method remittance tables Taxeroo has apply from this date (data/gst-quick/).
QUICK_TABLES_FROM = dt.date(2025, 4, 1)
#: A GST/HST account: the 9-digit business number, RT and a 4-digit reference number.
_GST_ACCOUNT = re.compile(r"^(\d{9}) ?RT ?(\d{4})$")


BUSINESS_TYPES = frozenset({"services", "goods_for_resale"})


@dataclass(frozen=True)
class QuickMethod:
    """Answers the quick method needs (RC4058)."""

    business_type: str  # "services" or "goods_for_resale" (at least 40% goods for resale)
    credit_eligible: bool  # election in effect at the start of the fiscal year, or new registrant
    eligible_revenue_earlier_this_fiscal_year: Decimal  # used toward the $30,000 of the 1% credit
    revenue_over_400000: bool  # the $400,000 test
    excluded_profession: bool  # bookkeeping, tax or financial consulting, legal, accounting...


@dataclass(frozen=True)
class GstReturn:
    name: str
    account: str  # "123456789RT0001"
    province: str  # where the registrant's permanent establishment is
    period: TaxYear
    method: str
    frequency: str  # "monthly", "quarterly" or "annual"
    previous_year_taxable_supplies: Decimal | None  # for the assigned reporting period
    revenue: dict[str, Decimal]  # REVENUE_KEYS, excluding GST/HST and provincial sales tax
    tax: dict[str, Decimal]  # TAX_KEYS
    quick: QuickMethod | None = None  # required when method is "quick"


def read_gst_return(path: Path) -> GstReturn:
    try:
        with path.open("rb") as f:
            raw = tomllib.load(f, parse_float=Decimal)
    except FileNotFoundError:
        raise InputError(path, ["file not found"]) from None
    except tomllib.TOMLDecodeError as e:
        raise InputError(path, [f"not valid TOML: {e}"]) from e

    p = _Problems()
    p.keys("file", raw, {"format_version", "registrant", "period", "revenue", "tax"}, {"quick"})
    if raw.get("format_version", FORMAT_VERSION) != FORMAT_VERSION:
        p.add(f"format_version must be {FORMAT_VERSION}")

    reg = p.table("[registrant]", raw.get("registrant", {}))
    p.keys("[registrant]", reg, {"name", "account", "province"}, set())
    name = p.text("registrant.name", reg.get("name"))
    account = p.text("registrant.account", reg.get("account"))
    match = _GST_ACCOUNT.match(account)
    if account and not match:
        p.add("registrant.account must be a GST/HST account number such as 123456789RT0001")
    province = p.text("registrant.province", reg.get("province"))
    if province and province not in JURISDICTIONS:
        p.add(f"registrant.province must be one of {sorted(JURISDICTIONS)}")

    per = p.table("[period]", raw.get("period", {}))
    p.keys(
        "[period]",
        per,
        {"start", "end", "method", "frequency"},
        {"previous_year_taxable_supplies"},
    )
    start = p.date("period.start", per.get("start"))
    end = p.date("period.end", per.get("end"))
    if start and end and end < start:
        p.add("period.end must not be before period.start")
    frequency = p.text("period.frequency", per.get("frequency"))
    if frequency and frequency not in FREQUENCIES:
        p.add(f"period.frequency must be one of {sorted(FREQUENCIES)}")
    elif frequency and start and end and (end - start).days + 1 > FREQUENCIES[frequency]:
        p.add(f"a {frequency} reporting period can't be {(end - start).days + 1} days long")
    previous = None
    if "previous_year_taxable_supplies" in per:
        previous = p.money(
            "period.previous_year_taxable_supplies", per["previous_year_taxable_supplies"]
        )
    method = p.text("period.method", per.get("method"))
    if method and method not in METHODS:
        p.add(f"period.method must be one of {sorted(METHODS)}")

    revenue = _amounts(p, "revenue", raw.get("revenue", {}), REVENUE_KEYS)
    tax = _amounts(p, "tax", raw.get("tax", {}), TAX_KEYS)
    quick = None
    if "quick" in raw:
        quick = _quick(p, raw["quick"])
    if method == "quick":
        if quick is None:
            p.add('[quick] is required when period.method is "quick"')
        if tax.get("meals_entertainment_itcs_claimed_in_full"):
            p.add(
                "tax.meals_entertainment_itcs_claimed_in_full must be 0 under the quick method, "
                "which allows no input tax credits on operating expenses"
            )

    if p.items or start is None or end is None:
        raise InputError(path, p.items)
    return GstReturn(
        name,
        f"{match.group(1)}RT{match.group(2)}" if match else account,
        province,
        TaxYear(start, end),
        method,
        frequency,
        previous,
        revenue,
        tax,
        quick,
    )


def _amounts(p: _Problems, section: str, value: Any, keys: tuple[str, ...]) -> dict[str, Decimal]:
    table = p.table(f"[{section}]", value)
    p.keys(f"[{section}]", table, set(keys), set())
    amounts = {k: p.money(f"{section}.{k}", table.get(k)) for k in keys}
    for k, amount in amounts.items():
        if amount < 0:
            p.add(f"{section}.{k} must not be negative")
    return amounts


def _quick(p: _Problems, value: Any) -> QuickMethod:
    t = p.table("[quick]", value)
    keys = {
        "business_type",
        "credit_eligible",
        "eligible_revenue_earlier_this_fiscal_year",
        "revenue_over_400000",
        "excluded_profession",
    }
    p.keys("[quick]", t, keys, set())
    business = p.text("quick.business_type", t.get("business_type"))
    if business and business not in BUSINESS_TYPES:
        p.add(f"quick.business_type must be one of {sorted(BUSINESS_TYPES)}")
    earlier = p.money(
        "quick.eligible_revenue_earlier_this_fiscal_year",
        t.get("eligible_revenue_earlier_this_fiscal_year"),
    )
    if earlier < 0:
        p.add("quick.eligible_revenue_earlier_this_fiscal_year must not be negative")
    return QuickMethod(
        business,
        p.flag("quick.credit_eligible", t.get("credit_eligible")),
        earlier,
        p.flag("quick.revenue_over_400000", t.get("revenue_over_400000")),
        p.flag("quick.excluded_profession", t.get("excluded_profession")),
    )


def scope_problems(ret: GstReturn) -> list[str]:
    """Reasons this return is outside what Taxeroo can prepare yet."""
    problems = []
    if ret.method == "quick" and ret.quick is not None:
        if ret.quick.revenue_over_400000:
            problems.append("the quick method is only for revenue of $400,000 or less (RC4058)")
        if ret.quick.excluded_profession:
            problems.append(
                "the quick method isn't available for bookkeeping, financial or tax consulting, "
                "tax return preparation, legal, accounting or actuarial services (RC4058)"
            )
        if ret.period.start < QUICK_TABLES_FROM:
            problems.append(
                f"quick method rates before {QUICK_TABLES_FROM} weren't researched "
                "(data/gst-quick/source.toml)"
            )
    if ret.province == "QC":
        problems.append("in Quebec, Revenu Québec administers the GST/HST; not supported")
    return problems
