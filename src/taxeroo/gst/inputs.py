# SPDX-License-Identifier: GPL-3.0-or-later
"""Read and validate ``gst-hst.toml``, one GST/HST reporting period (docs/input-format.md,
"gst-hst.toml"). Every problem is reported at once, as for ``return.toml``."""

from __future__ import annotations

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
#: A GST/HST account: the 9-digit business number, RT and a 4-digit reference number.
_GST_ACCOUNT = re.compile(r"^(\d{9}) ?RT ?(\d{4})$")


@dataclass(frozen=True)
class GstReturn:
    name: str
    account: str  # "123456789RT0001"
    province: str  # where the registrant's permanent establishment is
    period: TaxYear
    method: str
    revenue: dict[str, Decimal]  # REVENUE_KEYS, excluding GST/HST and provincial sales tax
    tax: dict[str, Decimal]  # TAX_KEYS


def read_gst_return(path: Path) -> GstReturn:
    try:
        with path.open("rb") as f:
            raw = tomllib.load(f, parse_float=Decimal)
    except FileNotFoundError:
        raise InputError(path, ["file not found"]) from None
    except tomllib.TOMLDecodeError as e:
        raise InputError(path, [f"not valid TOML: {e}"]) from e

    p = _Problems()
    p.keys("file", raw, {"format_version", "registrant", "period", "revenue", "tax"}, set())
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
    p.keys("[period]", per, {"start", "end", "method"}, set())
    start = p.date("period.start", per.get("start"))
    end = p.date("period.end", per.get("end"))
    if start and end and end < start:
        p.add("period.end must not be before period.start")
    if start and end and (end - start).days + 1 > 366:
        p.add("a GST/HST reporting period can't be longer than a year")
    method = p.text("period.method", per.get("method"))
    if method and method not in METHODS:
        p.add(f"period.method must be one of {sorted(METHODS)}")

    revenue = _amounts(p, "revenue", raw.get("revenue", {}), REVENUE_KEYS)
    tax = _amounts(p, "tax", raw.get("tax", {}), TAX_KEYS)

    if p.items or start is None or end is None:
        raise InputError(path, p.items)
    return GstReturn(
        name,
        f"{match.group(1)}RT{match.group(2)}" if match else account,
        province,
        TaxYear(start, end),
        method,
        revenue,
        tax,
    )


def _amounts(p: _Problems, section: str, value: Any, keys: tuple[str, ...]) -> dict[str, Decimal]:
    table = p.table(f"[{section}]", value)
    p.keys(f"[{section}]", table, set(keys), set())
    amounts = {k: p.money(f"{section}.{k}", table.get(k)) for k in keys}
    for k, amount in amounts.items():
        if amount < 0:
            p.add(f"{section}.{k} must not be negative")
    return amounts


def scope_problems(ret: GstReturn) -> list[str]:
    """Reasons this return is outside what Taxeroo can prepare yet."""
    problems = []
    if ret.method == "quick":
        problems.append("the quick method isn't supported yet (docs/research/gst-hst.md)")
    if ret.province == "QC":
        problems.append("in Quebec, Revenu Québec administers the GST/HST; not supported")
    return problems
