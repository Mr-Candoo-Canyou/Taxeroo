# SPDX-License-Identifier: GPL-3.0-or-later
"""The GIFI item table and the validity checks RC4088 states.

Source: RC4088 General Index of Financial Information (GIFI), RC4088(E) Rev. 23,
https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/rc4088/general-index-financial-information-gifi.html
(modified 2023-08-24, read 2026-12-18). ``data/gifi/README.md`` explains the table,
the checks and the rounding decision.
"""

from __future__ import annotations

import csv
import tomllib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

RC4088_URL = (
    "https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/"
    "rc4088/general-index-financial-information-gifi.html"
)
RC4088 = f"RC4088(E) Rev. 23, {RC4088_URL}"

SECTIONS = frozenset(
    {
        "Current assets",
        "Capital assets",
        "Long-term assets",
        "Assets held in trust and total assets",
        "Current liabilities",
        "Long-term liabilities",
        "Shareholder equity",
        "Partners' capital",
        "Retained earnings",
        "Income statement information",
        "Other comprehensive income",
        "Revenue",
        "Cost of sales",
        "Operating expenses",
        "Farming revenue",
        "Farming expenses",
        "Net income, extraordinary items and income taxes",
    }
)

#: Codes 0001 to 0003 are text fields (operating name, description, sequence number).
TEXT_CODES = frozenset({"0001", "0002", "0003"})


#: Net lines that RC4088 defines from other items, so no account maps to them directly:
#: 8519 "the net amount of item 8089 – Total sales of goods and services, less item 8518",
#: 9369 = 8299 − 9368, 9899 = 9659 − 9898, 9970 = 9369 + 9899, and 9999, "the net amount
#: of" 9970 and the extraordinary items and taxes. Items named "Total ..." are also computed.
NET_CODES = frozenset({"8519", "9369", "9899", "9970", "9999"})


def is_computed(item: GifiItem) -> bool:
    """True for totals and net lines, which Taxeroo computes rather than reads from accounts."""
    return item.name.startswith("Total") or item.code in NET_CODES


class GifiTableError(ValueError):
    """The GIFI item table is malformed or doesn't match its source record."""


@dataclass(frozen=True)
class GifiItem:
    code: str
    name: str
    section: str
    schedule: str
    marked: bool
    note: str


@dataclass(frozen=True)
class Finding:
    """A failed RC4088 validity check."""

    check: str
    message: str
    source: str


def default_table_path() -> Path:
    """The table shipped in the repository's ``data/gifi`` folder."""
    return Path(__file__).resolve().parents[2] / "data" / "gifi" / "rc4088-rev23-items.csv"


def load_table(path: Path | None = None) -> dict[str, GifiItem]:
    """Load the GIFI item table and check it against ``source.toml`` beside it."""
    path = path or default_table_path()
    with (path.parent / "source.toml").open("rb") as f:
        source = tomllib.load(f)
    if source.get("items_file") != path.name:
        raise GifiTableError(f"{path}: source.toml describes {source.get('items_file')!r}")

    items: dict[str, GifiItem] = {}
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        expected = ["code", "name", "section", "schedule", "marked", "note"]
        if reader.fieldnames != expected:
            raise GifiTableError(f"{path}: columns must be {expected}, not {reader.fieldnames}")
        for row in reader:
            item = _item(path, reader.line_num, row)
            if item.code in items:
                raise GifiTableError(f"{path}: line {reader.line_num}: duplicate code {item.code}")
            items[item.code] = item

    if len(items) != source.get("item_count"):
        raise GifiTableError(
            f"{path}: {len(items)} items, but source.toml says {source.get('item_count')}"
        )
    return items


def _item(path: Path, line: int, row: dict[str, str]) -> GifiItem:
    code, name, section = row["code"], row["name"], row["section"]
    where = f"{path}: line {line}"
    if len(code) != 4 or not code.isdigit():
        raise GifiTableError(f"{where}: code {code!r} is not four digits")
    if not name.strip() or name != name.strip():
        raise GifiTableError(f"{where}: name {name!r} is empty or has stray spaces")
    if section not in SECTIONS:
        raise GifiTableError(f"{where}: unknown section {section!r}")
    if row["schedule"] not in {"100", "125"}:
        raise GifiTableError(f"{where}: schedule must be 100 or 125")
    if row["marked"] not in {"", "*"}:
        raise GifiTableError(f"{where}: marked must be empty or '*'")
    return GifiItem(code, name, section, row["schedule"], row["marked"] == "*", row["note"])


def to_whole_dollars(amount: Decimal) -> int:
    """Round an amount to whole dollars, halves away from zero.

    RC4088: "Report your financial statement amounts in actual dollars. Do not report
    cents", with the example "report cash of $10,500.75 as 10501". RC4088 gives no example
    of exactly 50 cents; rounding halves away from zero is Taxeroo's choice
    (data/gifi/README.md, "Rounding to whole dollars, and the totals").
    """
    return int(amount.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def check(
    amounts: Mapping[str, int | Decimal], table: Mapping[str, GifiItem] | None = None
) -> list[Finding]:
    """Apply RC4088's validity checks to one corporation's GIFI amounts.

    ``amounts`` maps GIFI codes to whole-dollar amounts (negative where RC4088 says to
    "mark negative amounts using brackets or a minus sign"). Text fields 0001 to 0003 are
    not amounts and must not be passed. Returns an empty list when every check passes.
    """
    table = table if table is not None else load_table()
    findings: list[Finding] = []

    def fail(check: str, message: str, quote: str) -> None:
        findings.append(Finding(check, message, f'{RC4088}: "{quote}"'))

    for code, value in sorted(amounts.items()):
        if code not in table or code in TEXT_CODES:
            fail(
                "known_code",
                f"{code} is not a GIFI amount item",
                "Complete listing of the GIFI items",
            )
        elif isinstance(value, bool) or Decimal(value) != Decimal(value).to_integral_value():
            fail("whole_dollars", f"{code} has cents: {value}", "Do not report cents.")

    def has_any(low: int, high: int) -> bool:
        return any(c.isdigit() and low <= int(c) <= high for c in amounts)

    farm_revenue = has_any(9370, 9659)
    farm_expenses = has_any(9660, 9898)
    required: list[tuple[str, bool, str]] = [
        ("2599", True, "must be reported"),
        ("3499", True, "must be reported"),
        ("3620", True, "must be reported"),
        ("8299", not farm_revenue, "must be reported if there is no farming revenue"),
        ("9368", not farm_expenses, "must be reported if there are no farming expenses"),
        (
            "9659",
            not has_any(8000, 8299),
            "must be reported if there are no amounts under any of items 8000 to 8299",
        ),
        (
            "9898",
            not has_any(8300, 9368),
            "must be reported if there are no amounts under any of items 8300 to 9368",
        ),
        ("3849", has_any(3660, 3849), "must be reported if you are reporting retained earnings"),
        ("9999", True, "Item 9999 must be reported"),
    ]
    for code, needed, quote in required:
        if needed and code not in amounts:
            fail("required_item", f"{code} {table[code].name} is required", quote)

    def amount(code: str) -> Decimal:
        return Decimal(amounts.get(code, 0))

    def equation(
        name: str, codes: tuple[str, ...], holds: Callable[[], bool], text: str, quote: str
    ) -> None:
        if all(c in amounts for c in codes) and not holds():
            fail(name, text, quote)

    equation(
        "balance_sheet",
        ("2599", "3499", "3620"),
        lambda: amount("2599") == amount("3499") + amount("3620"),
        f"2599 ({amount('2599')}) must equal 3499 ({amount('3499')}) + 3620 ({amount('3620')})",
        "total assets = (equals) total liabilities + (plus) total equity",
    )
    equation(
        "net_non_farming_income",
        ("8299", "9368", "9369"),
        lambda: amount("8299") - amount("9368") == amount("9369"),
        f"8299 ({amount('8299')}) − 9368 ({amount('9368')}) must equal 9369 ({amount('9369')})",
        "total revenue − (minus) total expenses = (equals) net non-farming income",
    )
    equation(
        "net_farm_income",
        ("9659", "9898", "9899"),
        lambda: amount("9659") - amount("9898") == amount("9899"),
        f"9659 ({amount('9659')}) − 9898 ({amount('9898')}) must equal 9899 ({amount('9899')})",
        "total farm revenue − (minus) total farm expenses = (equals) net farm income",
    )
    equation(
        "total_expenses",
        ("8518", "9367", "9368"),
        lambda: amount("8518") + amount("9367") == amount("9368"),
        f"9368 ({amount('9368')}) must equal 8518 ({amount('8518')}) + 9367 ({amount('9367')}),"
        " as in RC4088's Appendix B",
        "9368 = 8518 + 9367",
    )
    equation(
        "net_income_before_taxes",
        ("9970",),
        lambda: amount("9369") + amount("9899") == amount("9970"),
        f"9970 ({amount('9970')}) must equal 9369 ({amount('9369')}) + 9899 ({amount('9899')})",
        "the sum of item 9369 – Net non-farming income, and item 9899 – Net farm income",
    )
    equation(
        "retained_earnings_end",
        ("3600", "3849"),
        lambda: amount("3600") == amount("3849"),
        f"3849 ({amount('3849')}) must equal 3600 ({amount('3600')})",
        "should be the same amount reported under item 3600 – Retained earnings/deficit",
    )
    equation(
        "net_income_to_retained_earnings",
        ("3680", "9999"),
        lambda: (
            amount("3680") in {amount("9999") + amount("9998"), amount("9999") - amount("9998")}
        ),
        f"3680 ({amount('3680')}) must equal 9999 ({amount('9999')})"
        + (f" plus or minus 9998 ({amount('9998')})" if "9998" in amounts else ""),
        "item 3680 should be equal to item 9999 plus or minus item 9998",
    )
    return findings
