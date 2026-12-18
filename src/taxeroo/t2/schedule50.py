# SPDX-License-Identifier: GPL-3.0-or-later
"""Schedule 50, Shareholder Information.

From the form T2 SCH 50 E (19), "Shareholder Information (2006 and later tax years)", read
from a copy hosted by CCH (third party), since canada.ca's PDF can't be fetched:
https://www.cchwebsites.com/content/pdf/tax_forms/ca/en/t2sch50.pdf

- "All private corporations must complete this schedule for any shareholder who holds 10%
  or more of the corporation's common and/or preferred shares."
- "Provide only one number (business number, partnership account number, social insurance
  number or trust number) per shareholder."
- Line 100 "Name of shareholder", with the shareholder's type (corporation, partnership,
  individual or trust) in brackets after the name; 200 "Business number or partnership
  account number"; 300 "Social insurance number"; 350 "Trust number"; 400 "Percentage
  common shares"; 500 "Percentage preferred shares".

Schedule 50 is a list, not an amount, so it is built here rather than as engine rules.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from taxeroo.inputs import ReturnFile

FORM = "T2 SCH 50 E (19), 2006 and later tax years (copy hosted by CCH)"
THRESHOLD = Decimal(10)
_IDENTIFIER_LINES = {
    "business_number": "200",
    "social_insurance_number": "300",
    "trust_number": "350",
}


@dataclass(frozen=True)
class Row:
    """One shareholder's line on Schedule 50, by line number."""

    lines: dict[str, str]


@dataclass(frozen=True)
class Schedule50:
    rows: tuple[Row, ...]
    warnings: tuple[str, ...]


def build(ret: ReturnFile) -> Schedule50:
    """The Schedule 50 rows for every shareholder holding 10% or more of either class."""
    if not ret.status.ccpc_throughout_year:
        # A CCPC is a private corporation; other corporations are outside the MVP profile.
        return Schedule50((), ("Schedule 50 is built only for CCPCs so far",))
    rows: list[Row] = []
    warnings: list[str] = []
    for sh in ret.shareholders:
        if max(sh.common_shares_percent, sh.preferred_shares_percent) < THRESHOLD:
            continue
        lines = {"100": f"{sh.name} ({sh.kind})"}
        if sh.identifier_kind and sh.identifier:
            lines[_IDENTIFIER_LINES[sh.identifier_kind]] = sh.identifier
        else:
            warnings.append(
                f"{sh.name}: no business, social insurance or trust number given "
                "(Schedule 50 asks for one)"
            )
        lines["400"] = _percent(sh.common_shares_percent)
        lines["500"] = _percent(sh.preferred_shares_percent)
        rows.append(Row(lines))
    if not rows:
        warnings.append(
            "No shareholder holds 10% or more of the common or preferred shares: check that "
            "every such shareholder is listed under [[shareholders]]"
        )
    return Schedule50(tuple(rows), tuple(warnings))


def _percent(value: Decimal) -> str:
    return "" if value == 0 else f"{value.normalize():f}"
