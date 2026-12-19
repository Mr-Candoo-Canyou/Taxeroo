# SPDX-License-Identifier: GPL-3.0-or-later
"""Turn the parsed inputs into the flat facts the rules read (``ctx.input(key)``).

Keys:

- ``gifi.<code>``: the GIFI amount as filed (whole dollars, RC4088 signs), as a Decimal.
- ``schedule1.meals_and_entertainment``, ``schedule1.club_dues``, ``schedule1.other_additions``,
  ``schedule1.other_deductions``: totals of the user's Schedule 1 adjustments. Present only
  when the user entered at least one of that kind, so a rule can tell "none entered" from 0.
- ``status.<answer>``: the five status answers.
- ``corporation.jurisdiction``: the two-letter province or territory code (line 750).
- ``payments.instalments``: tax instalments paid for the year (line 840).
- ``schedule4``: non-capital losses brought forward and how much to apply, from
  ``[schedule4]`` when the return has that section.
- ``schedule2``: charitable donations made and brought forward, and how much to apply,
  from ``[schedule2]`` when the return has that section.
- ``schedule7.related_expenses``: expenses related to the income from property, from
  ``[schedule7]`` when the return has that section.
- ``schedule3``: taxable dividends paid and last year's RDTOH, from ``[schedule3]`` when
  the return has that section.
- ``schedule53``: last year's general rate income pool figures, from ``[schedule53]``.
- ``schedule8.classes``: the CCA classes from ``[schedule8]``, when the return has that
  section (an empty tuple means no depreciable property).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict
from decimal import Decimal

from taxeroo.gifi_statements import GifiStatements
from taxeroo.inputs import ReturnFile

_ADJUSTMENT_FACTS = {
    "meals_and_entertainment": "schedule1.meals_and_entertainment",
    "club_dues": "schedule1.club_dues",
    "other_addition": "schedule1.other_additions",
    "other_deduction": "schedule1.other_deductions",
}


def build_facts(
    ret: ReturnFile, statements: GifiStatements, extra: Mapping[str, object] | None = None
) -> dict[str, object]:
    facts: dict[str, object] = {f"gifi.{c}": Decimal(a) for c, a in statements.amounts.items()}
    adjustments: dict[str, Decimal] = {}
    for adj in ret.adjustments:
        key = _ADJUSTMENT_FACTS[adj.kind]
        adjustments[key] = adjustments.get(key, Decimal(0)) + adj.amount
    facts |= adjustments
    facts |= {f"status.{k}": v for k, v in asdict(ret.status).items()}
    facts["corporation.jurisdiction"] = ret.corporation.jurisdiction
    facts["payments.instalments"] = ret.instalments
    if ret.schedule8 is not None:
        facts["schedule8.classes"] = ret.schedule8
    if ret.schedule4 is not None:
        facts["schedule4"] = ret.schedule4
    if ret.schedule2 is not None:
        facts["schedule2"] = ret.schedule2
    if ret.schedule3 is not None:
        facts["schedule3"] = ret.schedule3
    if ret.schedule53 is not None:
        facts["schedule53"] = ret.schedule53
    if ret.schedule7 is not None:
        facts["schedule7.related_expenses"] = ret.schedule7.related_expenses
    facts |= dict(extra or {})
    return facts
