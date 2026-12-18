# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the GIFI balance sheet (Schedule 100) and income statement (Schedule 125)
from a pre-closing trial balance.

Steps, as decided in ``data/gifi/README.md`` ("Rounding to whole dollars, and the totals"):

1. Add the accounts mapped to each GIFI item (exact cents) and put the amount in RC4088's
   sign: assets and expenses as they stand in the books, and liabilities, equity and
   revenue with the sign reversed, so that each shows positive in its normal case. RC4088's
   Appendix D shows accumulated amortization and a deficit in brackets and expenses and
   income taxes as positive figures.
2. Round each item once to whole dollars (:func:`taxeroo.gifi.to_whole_dollars`).
3. Compute every total and net line from the rounded items (:data:`TOTALS`).
4. If rounding leaves the balance sheet out (2599 ≠ 3499 + 3620), move the difference one
   dollar at a time onto the items with the largest rounding remainder in the needed
   direction, so that no item ends up more than a dollar from its exact amount. Every
   adjustment is returned for the worksheet.

Not supported yet (raises :class:`UnsupportedItems`): inventory items, farming, other
comprehensive income, extraordinary and unusual items, and partnership items.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from taxeroo.gifi import GifiItem, load_table, to_whole_dollars
from taxeroo.inputs import TrialBalance


class UnsupportedItems(ValueError):
    """The trial balance uses GIFI items this version can't put on the statements yet."""

    def __init__(self, problems: list[str]) -> None:
        self.problems = problems
        super().__init__("; ".join(problems))


def _in(low: int, high: int) -> Callable[[str], bool]:
    return lambda code: low <= int(code) <= high


# Items where the books' sign is reversed for the GIFI: liabilities, equity and retained
# earnings, and revenue. Everything else (assets, cost of sales, expenses, income taxes)
# keeps the books' sign.
_REVERSED = (_in(2600, 3849), _in(8000, 8299))


def reverses_sign(code: str) -> bool:
    return any(test(code) for test in _REVERSED)


_UNSUPPORTED: list[tuple[Callable[[str], bool], str]] = [
    (lambda c: c in {"8300", "8301", "8302", "8303", "8500", "8501", "8502", "8503"}, "inventory"),
    (_in(7000, 7020), "other comprehensive income"),
    (_in(9370, 9898), "farming"),
    (lambda c: c in {"9975", "9976", "9980", "9985", "9998"}, "extraordinary or unusual items"),
    (
        lambda c: (
            c in {"3545", "3546", "3547", "3548", "3550", "3551", "3552", "3553", "3554"}
            or c in {"3560", "3561", "3562", "3563", "3564", "3571", "3575", "3585"}
        ),
        "partnership items",
    ),
]


@dataclass(frozen=True)
class Total:
    """How a total or net line is computed, and from what source."""

    code: str
    formula: str
    basis: Literal["stated", "inferred"]
    quote: str
    compute: Callable[[Mapping[str, int]], int]
    always: bool = False  # reported even when nothing feeds it


def _sum_range(
    low: int, high: int, *, exclude: frozenset[str] = frozenset()
) -> Callable[[Mapping[str, int]], int]:
    return lambda a: sum(v for c, v in a.items() if low <= int(c) <= high and c not in exclude)


def _sum_codes(*codes: str, minus: tuple[str, ...] = ()) -> Callable[[Mapping[str, int]], int]:
    return lambda a: sum(a.get(c, 0) for c in codes) - sum(a.get(c, 0) for c in minus)


def _accumulated(
    table: Mapping[str, GifiItem], low: int, high: int, *, accumulated: bool
) -> Callable[[Mapping[str, int]], int]:
    def compute(a: Mapping[str, int]) -> int:
        return sum(
            v
            for c, v in a.items()
            if low <= int(c) <= high
            and table[c].name.startswith("Accumulated amortization") == accumulated
        )

    return compute


_CURRENT_ASSETS = (1000, 1486)
_TANGIBLE = (1600, 1922)
_INTANGIBLE = (2010, 2077)
_LONG_TERM_ASSETS = (2180, 2427)
_CURRENT_LIABILITIES = (2600, 2966)
_LONG_TERM_LIABILITIES = (3140, 3328)
_EQUITY_ITEMS = frozenset({"3500", "3520", "3540", "3541", "3542", "3543", "3570", "3580"})
_RETAINED_EARNINGS = (3660, 3745)
_SALES = (8000, 8053)
_REVENUE = (8000, 8250)
_COST_OF_SALES = (8304, 8461)
_OPERATING_EXPENSES = (8520, 9286)

#: Codes this module computes; a trial-balance account may not map to them.
COMPUTED = frozenset(
    {"1599", "2008", "2009", "2178", "2179", "2589", "2599", "3139", "3450", "3499", "3600"}
    | {"3620", "3640", "3680", "3849", "8089", "8299", "8518", "8519", "9367", "9368", "9369"}
    | {"9970", "9999"}
)


def totals(table: Mapping[str, GifiItem]) -> tuple[Total, ...]:
    """The totals, in the order they are computed (later ones use earlier ones)."""
    return (
        Total(
            "1599",
            "sum of items 1000 to 1486",
            "inferred",
            "Total current assets",
            _sum_range(*_CURRENT_ASSETS),
        ),
        Total(
            "2008",
            "sum of tangible capital assets, items 1600 to 1922",
            "stated",
            "Item 2008 – Total tangible capital assets, represents the sum of all tangible "
            "capital assets reported",
            _accumulated(table, *_TANGIBLE, accumulated=False),
        ),
        Total(
            "2009",
            "sum of accumulated amortization, items 1600 to 1922",
            "stated",
            "item 2009 – Total accumulated amortization of tangible capital assets, "
            "represents the sum of all the",
            _accumulated(table, *_TANGIBLE, accumulated=True),
        ),
        Total(
            "2178",
            "sum of intangible capital assets, items 2010 to 2077",
            "stated",
            "Item 2178 – Total intangible capital assets, represents the sum of all "
            "intangible capital assets reported",
            _accumulated(table, *_INTANGIBLE, accumulated=False),
        ),
        Total(
            "2179",
            "sum of accumulated amortization, items 2010 to 2077",
            "stated",
            "item 2179 – Total accumulated amortization of intangible capital assets, "
            "represents the sum of all the",
            _accumulated(table, *_INTANGIBLE, accumulated=True),
        ),
        Total(
            "2589",
            "sum of items 2180 to 2427",
            "inferred",
            "Total long-term assets",
            _sum_range(*_LONG_TERM_ASSETS),
        ),
        Total(
            "2599",
            "1599 + 2008 + 2009 + 2178 + 2179 + 2589 + 2590",
            "stated",
            "This item represents the total of all current, capital, long-term assets, and "
            "assets held in trust",
            _sum_codes("1599", "2008", "2009", "2178", "2179", "2589", "2590"),
            always=True,
        ),
        Total(
            "3139",
            "sum of items 2600 to 2966",
            "inferred",
            "Total current liabilities",
            _sum_range(*_CURRENT_LIABILITIES),
        ),
        Total(
            "3450",
            "sum of items 3140 to 3328",
            "inferred",
            "Total long-term liabilities",
            _sum_range(*_LONG_TERM_LIABILITIES),
        ),
        Total(
            "3499",
            "3139 + 3450 + 3460 + 3470",
            "stated",
            "This item represents the total of all current and long-term liabilities",
            _sum_codes("3139", "3450", "3460", "3470"),
            always=True,
        ),
        Total(
            "3680",
            "= 9999",
            "stated",
            "Any amount reported under this item should be equal to the amount reported "
            "under item 9999",
            _sum_codes("9999"),
            always=True,
        ),
        Total(
            "3849",
            "sum of items 3660 to 3745",
            "stated",
            "This item represents the sum of all retained earnings amounts",
            _sum_range(*_RETAINED_EARNINGS),
            always=True,
        ),
        Total(
            "3600",
            "= 3849",
            "stated",
            "An amount reported under this item should be the same amount reported under item 3600",
            _sum_codes("3849"),
            always=True,
        ),
        Total(
            "3620",
            "3500 + 3520 + 3540 to 3543 + 3570 + 3580 + 3600",
            "stated",
            "This item represents the sum of all shareholder equity amounts",
            _sum_codes(*sorted(_EQUITY_ITEMS), "3600"),
            always=True,
        ),
        Total(
            "3640",
            "3499 + 3620",
            "inferred",
            "Total liabilities and shareholder equity",
            _sum_codes("3499", "3620"),
            always=True,
        ),
    )


def income_totals() -> tuple[Total, ...]:
    return (
        Total(
            "8089",
            "sum of items 8000 to 8053",
            "inferred",
            "Total sales of goods and services",
            _sum_range(*_SALES),
        ),
        Total(
            "8299",
            "sum of items 8000 to 8250 (not 8089)",
            "stated",
            "This item represents the sum of all revenue amounts",
            _sum_range(*_REVENUE, exclude=frozenset({"8089"})),
            always=True,
        ),
        Total(
            "8518",
            "sum of items 8304 to 8461",
            "stated",
            "This item represents the sum of all cost of sales amounts.",
            _sum_range(*_COST_OF_SALES),
        ),
        Total(
            "8519",
            "8089 − 8518",
            "stated",
            "This item represents the net amount of item 8089 – Total sales of goods and "
            "services, less item 8518 – Cost of sales.",
            _sum_codes("8089", minus=("8518",)),
        ),
        Total(
            "9367",
            "sum of items 8520 to 9286",
            "stated",
            "This item represents the sum of all operating expense amounts.",
            _sum_range(*_OPERATING_EXPENSES),
        ),
        Total(
            "9368",
            "8518 + 9367",
            "stated",
            "Any amount reported under this item should be equal to the amount reported "
            "under item 8518 – Cost of sales, plus",
            _sum_codes("8518", "9367"),
            always=True,
        ),
        Total(
            "9369",
            "8299 − 9368",
            "stated",
            "The amount reported should be equal to the amount reported under item 8299 – "
            "Total revenue, minus",
            _sum_codes("8299", minus=("9368",)),
            always=True,
        ),
        Total(
            "9970",
            "9369 + 9899",
            "stated",
            "This item represents the sum of item 9369 – Net non-farming income, and item "
            "9899 – Net farm income.",
            _sum_codes("9369", "9899"),
            always=True,
        ),
        Total(
            "9999",
            "9970 − 9990 − 9995",
            "inferred",
            "This item represents the net amount of the following items:",
            _sum_codes("9970", minus=("9990", "9995")),
            always=True,
        ),
    )


@dataclass(frozen=True)
class RoundingAdjustment:
    code: str
    exact: Decimal
    rounded: int
    adjusted: int


@dataclass(frozen=True)
class GifiStatements:
    """The GIFI amounts as filed (whole dollars), with how they were reached."""

    amounts: dict[str, int]
    exact: dict[str, Decimal]
    adjustments: tuple[RoundingAdjustment, ...]
    totals: tuple[Total, ...]
    table: Mapping[str, GifiItem]

    def schedule(self, number: Literal["100", "125"]) -> dict[str, int]:
        return {c: a for c, a in self.amounts.items() if self.table[c].schedule == number}


def build(
    trial_balance: TrialBalance, table: Mapping[str, GifiItem] | None = None
) -> GifiStatements:
    """Build Schedules 100 and 125 from a pre-closing trial balance."""
    table = table if table is not None else load_table()
    exact: dict[str, Decimal] = {}
    problems: list[str] = []
    for code, balance in sorted(trial_balance.by_gifi().items()):
        if code in COMPUTED:
            problems.append(
                f"{code} {table[code].name} is computed by Taxeroo; map the "
                "account to the item it belongs to (opening retained earnings: 3660)"
            )
            continue
        for test, what in _UNSUPPORTED:
            if test(code):
                problems.append(f"{code} {table[code].name}: {what} not supported yet")
                break
        else:
            exact[code] = -balance if reverses_sign(code) else balance
    if problems:
        raise UnsupportedItems(problems)

    # Income statement first: 3680 (net income) and so the balance sheet depend on 9999.
    all_totals = income_totals() + totals(table)
    rounded = {code: to_whole_dollars(value) for code, value in exact.items()}
    adjusted = dict(rounded)
    amounts = _with_totals(adjusted, all_totals)
    adjustments: list[RoundingAdjustment] = []

    imbalance = amounts["2599"] - amounts["3499"] - amounts["3620"]
    if imbalance:
        direction = -1 if imbalance > 0 else 1  # the change needed in (A − L − E)
        # Each item moves (A − L − E) by +1 per dollar if it keeps the books' sign, and by
        # −1 if its sign is reversed. Choose items whose rounding error lies the other way.
        candidates = []
        for code, value in exact.items():
            if code == "3660":
                continue  # opening retained earnings must match last year's closing figure
            effect = -1 if reverses_sign(code) else 1
            step = direction * effect
            error = rounded[code] - value
            if error * step < 0:
                candidates.append((-abs(error), code, step))
        candidates.sort()
        if len(candidates) < abs(imbalance):  # not possible when the books balance
            raise ValueError(f"can't balance a rounding difference of {imbalance}")
        for _, code, step in candidates[: abs(imbalance)]:
            adjusted[code] += step
            adjustments.append(RoundingAdjustment(code, exact[code], rounded[code], adjusted[code]))
        amounts = _with_totals(adjusted, all_totals)

    return GifiStatements(amounts, exact, tuple(adjustments), all_totals, table)


def _with_totals(items: Mapping[str, int], all_totals: tuple[Total, ...]) -> dict[str, int]:
    amounts = dict(items)
    fed = set(items)
    for total in all_totals:
        value = total.compute(amounts)
        if total.always or _feeds(total, fed):
            amounts[total.code] = value
    return dict(sorted(amounts.items()))


def _feeds(total: Total, codes: set[str]) -> bool:
    """Whether any item exists that this total is computed from (so it is reported, even at 0)."""
    ranges = {
        "1599": _CURRENT_ASSETS,
        "2008": _TANGIBLE,
        "2009": _TANGIBLE,
        "2178": _INTANGIBLE,
        "2179": _INTANGIBLE,
        "2589": _LONG_TERM_ASSETS,
        "3139": _CURRENT_LIABILITIES,
        "3450": _LONG_TERM_LIABILITIES,
        "8089": _SALES,
        "8518": _COST_OF_SALES,
        "9367": _OPERATING_EXPENSES,
    }
    if total.code == "8519":  # gross profit only when there is a cost of sales
        return any(_COST_OF_SALES[0] <= int(c) <= _COST_OF_SALES[1] for c in codes)
    span = ranges.get(total.code)
    return span is not None and any(span[0] <= int(c) <= span[1] for c in codes)


__all__ = [
    "COMPUTED",
    "GifiStatements",
    "RoundingAdjustment",
    "Total",
    "UnsupportedItems",
    "build",
    "income_totals",
    "reverses_sign",
    "totals",
]
