# SPDX-License-Identifier: GPL-3.0-or-later
"""Read and validate a return's two input files: ``return.toml`` and ``trial-balance.csv``.

The formats are described in ``docs/input-format.md`` (proposed in ``docs/MVP.md``,
section 4). Parsing stops at well-formed, typed records; nothing downstream reads files.
Whether a valid return is inside what Taxeroo can prepare yet is a separate question,
answered by :func:`scope_problems`.
"""

from __future__ import annotations

import csv
import datetime as dt
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from taxeroo.gifi import TEXT_CODES, GifiItem, is_computed, load_table

T4012_CH1 = (
    "T4012 (2025), chapter 1, "
    "https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4012/"
    "t2-corporation-income-tax-guide-chapter-1-page-1-t2-return.html"
)

FORMAT_VERSION = 1

#: Province and territory codes (ISO 3166-2:CA), for line 750.
JURISDICTIONS = frozenset(
    {"AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "QC", "SK", "YT"}
)
#: Jurisdictions Taxeroo can calculate so far (NIGHTLY.md: Nunavut first).
SUPPORTED_JURISDICTIONS = frozenset({"NU"})

ADJUSTMENT_KINDS = frozenset({"meals_and_entertainment", "other_addition", "other_deduction"})

#: T4012 ch. 1, line 001: "The BN (business number) is a 15-character number composed of
#: three parts": nine characters that "identify your business", "RC", which "identifies the
#: corporation income tax program", and four that "identify the particular program account".
_BUSINESS_NUMBER = re.compile(r"^(\d{9}) ?RC ?(\d{4})$")
#: T4012 ch. 1: "A fiscal period cannot be longer than 53 weeks (371 days)."
MAX_TAX_YEAR_DAYS = 371

TRIAL_BALANCE_COLUMNS = ["account_number", "account_name", "gifi_code", "balance"]


class InputError(ValueError):
    """One or more problems in an input file. ``problems`` lists them all."""

    def __init__(self, path: Path, problems: list[str]) -> None:
        self.path = path
        self.problems = problems
        super().__init__(f"{path}: " + "; ".join(problems))


@dataclass(frozen=True)
class Corporation:
    name: str
    business_number: str  # normalized: 123456789RC0001
    jurisdiction: str


@dataclass(frozen=True)
class TaxYear:
    start: dt.date
    end: dt.date

    @property
    def days(self) -> int:
        """Number of days in the tax year, counting both the first and the last day."""
        return (self.end - self.start).days + 1


@dataclass(frozen=True)
class Status:
    ccpc_throughout_year: bool
    associated_or_related: bool
    first_return: bool
    personal_services_business: bool
    taxable_capital_over_10_million: bool


@dataclass(frozen=True)
class Shareholder:
    name: str
    common_shares_percent: Decimal
    preferred_shares_percent: Decimal


@dataclass(frozen=True)
class Adjustment:
    kind: str
    amount: Decimal
    note: str


@dataclass(frozen=True)
class ReturnFile:
    corporation: Corporation
    tax_year: TaxYear
    status: Status
    shareholders: tuple[Shareholder, ...]
    adjustments: tuple[Adjustment, ...]
    instalments: Decimal


@dataclass(frozen=True)
class Account:
    number: str
    name: str
    gifi_code: str
    balance: Decimal  # debits positive, credits negative


@dataclass(frozen=True)
class TrialBalance:
    accounts: tuple[Account, ...]

    def by_gifi(self) -> dict[str, Decimal]:
        """Exact (cent) totals per GIFI code, before any rounding."""
        totals: dict[str, Decimal] = {}
        for account in self.accounts:
            totals[account.gifi_code] = totals.get(account.gifi_code, Decimal(0)) + account.balance
        return totals


class _Problems:
    """Collects every problem in a file, so the user sees them all at once."""

    def __init__(self) -> None:
        self.items: list[str] = []

    def add(self, message: str) -> None:
        self.items.append(message)

    def keys(
        self, where: str, table: Mapping[str, Any], required: set[str], optional: set[str]
    ) -> bool:
        ok = True
        for key in sorted(required - table.keys()):
            self.add(f"{where}: missing '{key}'")
            ok = False
        for key in sorted(table.keys() - required - optional):
            self.add(f"{where}: unknown key '{key}'")
        return ok

    def table(self, where: str, value: Any) -> dict[str, Any]:
        if not isinstance(value, dict):
            self.add(f"{where} must be a table")
            return {}
        return value

    def text(self, where: str, value: Any) -> str:
        if not isinstance(value, str) or not value.strip():
            self.add(f"{where} must be non-empty text")
            return ""
        return value.strip()

    def flag(self, where: str, value: Any) -> bool:
        if not isinstance(value, bool):
            self.add(f"{where} must be true or false")
            return False
        return value

    def date(self, where: str, value: Any) -> dt.date | None:
        if not isinstance(value, dt.date) or isinstance(value, dt.datetime):
            self.add(f"{where} must be a date such as 2026-12-31")
            return None
        return value

    def money(self, where: str, value: Any, *, positive: bool = False) -> Decimal:
        if isinstance(value, bool) or not isinstance(value, int | Decimal):
            self.add(f"{where} must be a number")
            return Decimal(0)
        amount = Decimal(value)
        if not amount.is_finite() or amount != amount.quantize(Decimal("0.01")):
            self.add(f"{where} must be dollars and cents, at most two decimal places")
        elif amount < 0 or (positive and amount == 0):
            self.add(f"{where} must be {'more than zero' if positive else 'zero or more'}")
        return amount

    def percent(self, where: str, value: Any) -> Decimal:
        if isinstance(value, bool) or not isinstance(value, int | Decimal):
            self.add(f"{where} must be a number")
            return Decimal(0)
        number = Decimal(value)
        if not Decimal(0) <= number <= Decimal(100):
            self.add(f"{where} must be between 0 and 100")
        return number


def read_return(path: Path) -> ReturnFile:
    """Parse and validate ``return.toml``. Raises :class:`InputError` listing every problem."""
    try:
        with path.open("rb") as f:
            raw = tomllib.load(f, parse_float=Decimal)
    except tomllib.TOMLDecodeError as e:
        raise InputError(path, [f"not valid TOML: {e}"]) from e

    p = _Problems()
    p.keys(
        "file",
        raw,
        {"format_version", "corporation", "tax_year", "status", "payments"},
        {"shareholders", "schedule1"},
    )
    if raw.get("format_version", FORMAT_VERSION) != FORMAT_VERSION:
        p.add(f"format_version must be {FORMAT_VERSION}")

    corp = p.table("[corporation]", raw.get("corporation", {}))
    p.keys("[corporation]", corp, {"name", "business_number", "jurisdiction"}, set())
    name = p.text("corporation.name", corp.get("name"))
    bn_raw = p.text("corporation.business_number", corp.get("business_number"))
    bn_match = _BUSINESS_NUMBER.match(bn_raw)
    if bn_raw and not bn_match:
        p.add(
            "corporation.business_number must be 9 digits, then RC, then 4 digits, "
            f"such as 123456789RC0001 ({T4012_CH1}, line 001)"
        )
    business_number = f"{bn_match.group(1)}RC{bn_match.group(2)}" if bn_match else bn_raw
    jurisdiction = p.text("corporation.jurisdiction", corp.get("jurisdiction"))
    if jurisdiction and jurisdiction not in JURISDICTIONS:
        p.add(f"corporation.jurisdiction must be one of {sorted(JURISDICTIONS)}")

    year = p.table("[tax_year]", raw.get("tax_year", {}))
    p.keys("[tax_year]", year, {"start", "end"}, set())
    start = p.date("tax_year.start", year.get("start"))
    end = p.date("tax_year.end", year.get("end"))
    if start and end:
        if end < start:
            p.add("tax_year.end must not be before tax_year.start")
        elif (end - start).days + 1 > MAX_TAX_YEAR_DAYS:
            p.add(
                f"the tax year is {(end - start).days + 1} days; "
                f'"A fiscal period cannot be longer than 53 weeks (371 days)" ({T4012_CH1})'
            )

    st = p.table("[status]", raw.get("status", {}))
    status_keys = {
        "ccpc_throughout_year",
        "associated_or_related",
        "first_return",
        "personal_services_business",
        "taxable_capital_over_10_million",
    }
    p.keys("[status]", st, status_keys, set())
    status = Status(**{k: p.flag(f"status.{k}", st.get(k)) for k in sorted(status_keys)})

    shareholders: list[Shareholder] = []
    entries = raw.get("shareholders", [])
    if not isinstance(entries, list):
        p.add("[[shareholders]] must be an array of tables")
        entries = []
    for i, entry in enumerate(entries):
        where = f"shareholders[{i}]"
        sh = p.table(where, entry)
        p.keys(where, sh, {"name"}, {"common_shares_percent", "preferred_shares_percent"})
        if sh and not sh.keys() & {"common_shares_percent", "preferred_shares_percent"}:
            p.add(f"{where}: give common_shares_percent, preferred_shares_percent or both")
        shareholders.append(
            Shareholder(
                p.text(f"{where}.name", sh.get("name")),
                p.percent(f"{where}.common_shares_percent", sh.get("common_shares_percent", 0)),
                p.percent(
                    f"{where}.preferred_shares_percent", sh.get("preferred_shares_percent", 0)
                ),
            )
        )
    for kind in ("common", "preferred"):
        total = sum((getattr(s, f"{kind}_shares_percent") for s in shareholders), Decimal(0))
        if total > 100:
            p.add(f"shareholders hold {total}% of the {kind} shares in total; at most 100%")

    adjustments: list[Adjustment] = []
    sch1 = p.table("[schedule1]", raw.get("schedule1", {}))
    p.keys("[schedule1]", sch1, set(), {"adjustments"})
    adj_entries = sch1.get("adjustments", [])
    if not isinstance(adj_entries, list):
        p.add("[[schedule1.adjustments]] must be an array of tables")
        adj_entries = []
    for i, entry in enumerate(adj_entries):
        where = f"schedule1.adjustments[{i}]"
        adj = p.table(where, entry)
        p.keys(where, adj, {"kind", "amount"}, {"note"})
        kind = p.text(f"{where}.kind", adj.get("kind"))
        if kind and kind not in ADJUSTMENT_KINDS:
            p.add(f"{where}.kind must be one of {sorted(ADJUSTMENT_KINDS)}")
        note = adj.get("note", "")
        if kind.startswith("other_") or "note" in adj:
            note = p.text(f"{where}.note", note)
        adjustments.append(
            Adjustment(kind, p.money(f"{where}.amount", adj.get("amount"), positive=True), note)
        )

    pay = p.table("[payments]", raw.get("payments", {}))
    p.keys("[payments]", pay, {"instalments"}, set())
    instalments = p.money("payments.instalments", pay.get("instalments"))

    if p.items or start is None or end is None:
        raise InputError(path, p.items)
    return ReturnFile(
        Corporation(name, business_number, jurisdiction),
        TaxYear(start, end),
        status,
        tuple(shareholders),
        tuple(adjustments),
        instalments,
    )


def read_trial_balance(path: Path, gifi: Mapping[str, GifiItem] | None = None) -> TrialBalance:
    """Parse and validate ``trial-balance.csv``.

    Raises :class:`InputError` listing every problem.
    """
    gifi = gifi if gifi is not None else load_table()
    p = _Problems()
    accounts: list[Account] = []
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != TRIAL_BALANCE_COLUMNS:
            raise InputError(path, [f"the first row must be {','.join(TRIAL_BALANCE_COLUMNS)}"])
        seen: set[str] = set()
        for row in reader:
            where = f"line {reader.line_num}"
            if None in row or any(v is None for v in row.values()):
                p.add(f"{where}: expected {len(TRIAL_BALANCE_COLUMNS)} columns")
                continue
            number = p.text(f"{where}: account_number", row["account_number"])
            if number in seen:
                p.add(f"{where}: account number {number} appears twice")
            seen.add(number)
            name = p.text(f"{where}: account_name", row["account_name"])
            code = row["gifi_code"].strip()
            item = gifi.get(code)
            if item is None or code in TEXT_CODES:
                p.add(f"{where}: {code!r} is not a GIFI amount item (RC4088, Appendix A)")
            elif is_computed(item):
                p.add(
                    f"{where}: {code} {item.name} is a total that Taxeroo computes; "
                    "map the account to the item it belongs to"
                )
            balance = Decimal(0)
            try:
                balance = Decimal(row["balance"].strip())
            except InvalidOperation:
                p.add(f"{where}: balance {row['balance']!r} is not a number")
            else:
                if not balance.is_finite() or balance != balance.quantize(Decimal("0.01")):
                    p.add(f"{where}: balance must be dollars and cents, at most two decimal places")
            accounts.append(Account(number, name, code, balance))

    if not accounts and not p.items:
        p.add("no accounts")
    total = sum((a.balance for a in accounts if a.balance.is_finite()), Decimal(0))
    if accounts and total != 0:
        p.add(f"debits and credits don't balance: the balances add up to {total}, not 0")
    if p.items:
        raise InputError(path, p.items)
    return TrialBalance(tuple(accounts))


def scope_problems(ret: ReturnFile) -> list[str]:
    """Reasons this return is outside what Taxeroo can prepare yet (docs/MVP.md, section 1).

    An empty list means the return fits the MVP profile.
    """
    problems = []
    if ret.corporation.jurisdiction not in SUPPORTED_JURISDICTIONS:
        problems.append(
            f"jurisdiction {ret.corporation.jurisdiction}: only "
            f"{', '.join(sorted(SUPPORTED_JURISDICTIONS))} is supported so far"
        )
    s = ret.status
    for wrong, reason in [
        (not s.ccpc_throughout_year, "the corporation must be a CCPC throughout the tax year"),
        (s.associated_or_related, "related or associated corporations are not supported yet"),
        (s.first_return, "a first return (Schedule 101) is not supported yet"),
        (s.personal_services_business, "a personal services business is not supported"),
        (s.taxable_capital_over_10_million, "taxable capital over $10 million is not supported"),
    ]:
        if wrong:
            problems.append(reason)
    return problems
