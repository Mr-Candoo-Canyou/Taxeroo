# SPDX-License-Identifier: GPL-3.0-or-later
"""Filing and payment due dates.

T4012 (2025 guide), "Before you start",
https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/t2-corporation-income-tax-guide-before-you-start.html:

- "File your return within six months of the end of each tax year." The guide's examples:
  March 31 → September 30, June 30 → December 31, August 31 → February 28,
  September 23 → March 23, October 2 → April 2. So a year ending on the last day of a month
  is due on the last day of the sixth month after it.
- The balance of tax is generally due two months after the end of the tax year, or "the
  balance of tax is due three months after the end of the tax year" for a CCPC that meets
  the guide's conditions (claiming the SBD, and taxable income not over the business limit
  in the previous year), which depend on the previous year and so are left to the user.
- A due date on a weekend or holiday moves to the next business day; that isn't computed.
"""

from __future__ import annotations

import calendar
import datetime as dt


def add_months(day: dt.date, months: int) -> dt.date:
    """The same day ``months`` later, or the last day of that month when ``day`` is the last
    day of its month or the day doesn't exist (as in the guide's examples)."""
    month_index = day.month - 1 + months
    year, month = day.year + month_index // 12, month_index % 12 + 1
    last = calendar.monthrange(year, month)[1]
    if day.day == calendar.monthrange(day.year, day.month)[1]:
        return dt.date(year, month, last)
    return dt.date(year, month, min(day.day, last))


def filing_due(year_end: dt.date) -> dt.date:
    return add_months(year_end, 6)


def balance_due(year_end: dt.date, *, three_months: bool = False) -> dt.date:
    return add_months(year_end, 3 if three_months else 2)
