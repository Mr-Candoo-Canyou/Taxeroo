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

from taxeroo.engine import TaxYear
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
SUPPORTED_JURISDICTIONS = frozenset(
    {"BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "SK", "YT"}
)

SHAREHOLDER_KINDS = frozenset({"individual", "corporation", "partnership", "trust"})
#: Schedule 50 (T2 SCH 50 E (19)): line 200 "9 digits, 2 letters, and 4 digits. If not
#: registered, enter "NR""; line 300 "9 digits"; line 350 "T followed by 8 digits".
SHAREHOLDER_IDENTIFIERS = {
    "business_number": (re.compile(r"^(\d{9}[A-Z]{2}\d{4}|NR)$"), {"corporation", "partnership"}),
    "social_insurance_number": (re.compile(r"^\d{9}$"), {"individual"}),
    "trust_number": (re.compile(r"^T\d{8}$"), {"trust"}),
}

ADJUSTMENT_KINDS = frozenset(
    {"meals_and_entertainment", "club_dues", "other_addition", "other_deduction"}
)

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
class Status:
    ccpc_throughout_year: bool
    associated_or_related: bool
    first_return: bool
    personal_services_business: bool
    taxable_capital_over_10_million: bool
    #: Adjusted aggregate investment income for tax years that ended in the preceding
    #: calendar year was more than $50,000 (T2 line 417).
    investment_income_over_50000_last_year: bool
    #: Income from providing property or services to a private corporation in which the
    #: corporation, a shareholder or a non-arm's-length person has an interest (T4012 ch. 4).
    specified_corporate_income: bool


@dataclass(frozen=True)
class Shareholder:
    name: str
    kind: str  # individual, corporation, partnership or trust
    common_shares_percent: Decimal
    preferred_shares_percent: Decimal
    #: At most one of business_number (or partnership account number), social_insurance_number
    #: and trust_number: Schedule 50 says "Provide only one number ... per shareholder."
    identifier_kind: str | None = None
    identifier: str | None = None


@dataclass(frozen=True)
class Adjustment:
    kind: str
    amount: Decimal
    note: str


#: Schedule 141, GIFI additional information. Line numbers and questions from RC4088
#: (Rev. 23), "Completing the GIFI – Additional Information" and Appendix D, Example 3,
#: and the CRA page "What is Schedule 141":
#: https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/corporations/corporation-income-tax-return/completing-your-corporation-income-tax-t2-return/general-index-financial-information-gifi/what-schedule-141-notes-checklist.html
SCH141_PART1 = {
    "person_identified": "111",  # Can you identify the person primarily involved ...?
    "has_accounting_designation": "095",  # ... a professional designation in accounting?
    "connected_with_corporation": "097",  # Is that person connected with the corporation?
}
SCH141_INVOLVEMENT = {  # Part 2: "Choose one or more"
    "auditor_report": "300",
    "review_engagement_report": "301",
    "compilation_engagement": "302",
    "accounting_services": "303",
    "bookkeeping_services": "304",
    "other": "305",
}
SCH141_RESERVATION = "099"  # Part 3, only "If you selected option 300 or 301 in Part 2"
SCH141_PART4 = {
    "notes_prepared": "101",
    "subsequent_events": "104",
    "assets_reevaluated": "105",
    "contingent_liabilities": "106",
    "commitments": "107",
    "joint_venture_or_partnership_investments": "108",
    "impairment_or_fair_value_changes": "200",
    "derecognized_financial_instruments": "250",
    "hedge_accounting_applied": "255",
    "hedge_accounting_discontinued": "260",
    "opening_equity_adjusted": "265",
}
SCH141_PREPARER = {  # Part 5: preparer with a designation who is not the Part 1 person
    "prepared_return_and_financial_information": "310",
    "client_provided_financial_statements": "311",
    "client_provided_trial_balance": "312",
    "client_provided_general_ledger": "313",
    "other": "314",
}


@dataclass(frozen=True)
class Schedule141:
    """The user's answers to Schedule 141, with their line numbers in :meth:`lines`."""

    part1: Mapping[str, bool]  # empty when line 111 is answered "no": only 111 is kept
    involvement: tuple[str, ...]
    involvement_other: str
    reservation: bool | None
    part4: Mapping[str, bool]
    preparer: tuple[str, ...]
    preparer_other: str

    def lines(self) -> dict[str, bool]:
        """Each answered line: True for "yes" or a ticked box, False for "no"."""
        out = {SCH141_PART1[k]: v for k, v in self.part1.items()}
        out |= {SCH141_INVOLVEMENT[k]: True for k in self.involvement}
        if self.reservation is not None:
            out[SCH141_RESERVATION] = self.reservation
        out |= {SCH141_PART4[k]: v for k, v in self.part4.items()}
        out |= {SCH141_PREPARER[k]: True for k in self.preparer}
        return dict(sorted(out.items()))


@dataclass(frozen=True)
class Addition:
    """Depreciable property that became available for use in the tax year (Schedule 8,
    column 3)."""

    description: str
    cost: Decimal
    acquired: dt.date
    available_for_use: dt.date
    #: The user's answer to the accelerated and reaccelerated investment incentives'
    #: conditions: not previously owned by the corporation or a non-arm's-length person, and
    #: not acquired by a rollover (docs/input-format.md, [schedule8]).
    incentive_conditions_met: bool
    #: Regulations 1100(2.2)(e) and (f): bought from a non-arm's-length person, and the day
    #: from which that person had owned it continuously as depreciable property.
    from_non_arms_length: bool = False
    seller_owned_since: dt.date | None = None


@dataclass(frozen=True)
class Disposition:
    """Property of the class disposed of in the year (Schedule 8, column 9)."""

    description: str
    proceeds: Decimal  # proceeds of disposition, but not more than the property's capital cost


@dataclass(frozen=True)
class CcaClass:
    """One capital cost allowance class (a Schedule 8 row)."""

    number: str
    opening_ucc: Decimal
    additions: tuple[Addition, ...]
    dispositions: tuple[Disposition, ...]
    property_remaining: bool  # False: no property of the class is left at the year-end
    claim: Decimal | None  # None: claim the maximum


@dataclass(frozen=True)
class LossBalance:
    """An unused non-capital loss brought forward (Schedule 4, Part 6, by year of origin)."""

    year_end: dt.date  # end of the tax year in which the loss arose
    balance: Decimal  # unused at the end of the previous tax year


@dataclass(frozen=True)
class Schedule4:
    """Non-capital losses of previous years, and how much of them to apply (line 130)."""

    losses: tuple[LossBalance, ...]
    apply: Decimal | None  # None: apply as much as the year's income allows
    #: Lines 901, 902 and 903: this year's loss carried back to the first, second and third
    #: previous tax years.
    carryback: tuple[Decimal, Decimal, Decimal] = (Decimal(0), Decimal(0), Decimal(0))


@dataclass(frozen=True)
class DonationBalance:
    """Unused charitable donations brought forward (Schedule 2, Part 6, by year of origin)."""

    year_end: dt.date  # end of the tax year in which the gifts were made
    balance: Decimal  # unused at the end of the previous tax year


@dataclass(frozen=True)
class Schedule2:
    """Charitable donations (Schedule 2, Part 1), and how much of them to apply (line 260)."""

    made: Decimal  # line 210: total charitable donations made in the current year
    carried_forward: tuple[DonationBalance, ...]
    apply: Decimal | None  # None: apply as much as the limit allows


@dataclass(frozen=True)
class Schedule7:
    """Answers Schedule 7 needs beyond the books: expenses deducted in the books that relate
    to the income from property (Canadian interest, GIFI 8092 to 8094), since Part 1's "Total
    income from property" is net of them."""

    related_expenses: Decimal


@dataclass(frozen=True)
class Schedule3:
    """Taxable dividends paid (Schedule 3, Part 3) and last year's refundable dividend tax on
    hand (T2 page 7), for the dividend refund."""

    taxable_dividends_paid: Decimal  # line 460: those that qualify for a dividend refund
    eligible_dividends_paid: Decimal  # line 465: eligible dividends included in line 460
    erdtoh_end_of_previous_year: Decimal  # T2 line 520 (last year's line 530)
    nerdtoh_end_of_previous_year: Decimal  # T2 line 535 (last year's line 545)
    erdtoh_refund_previous_year: Decimal  # T2 line 570
    nerdtoh_refund_previous_year: Decimal  # T2 line 575


@dataclass(frozen=True)
class Schedule53:
    """Last year's general rate income pool figures (Schedule 53, lines 100, 300 and 310)."""

    grip_end_of_previous_year: Decimal  # line 100 (can be negative)
    eligible_dividends_paid_previous_year: Decimal  # line 300
    excessive_designations_previous_year: Decimal  # line 310


@dataclass(frozen=True)
class ReturnFile:
    corporation: Corporation
    tax_year: TaxYear
    status: Status
    shareholders: tuple[Shareholder, ...]
    adjustments: tuple[Adjustment, ...]
    instalments: Decimal
    schedule141: Schedule141 | None = None  # None: not answered yet
    schedule8: tuple[CcaClass, ...] | None = None  # None: not answered yet; () no property
    schedule4: Schedule4 | None = None  # None: not answered yet
    schedule2: Schedule2 | None = None  # None: not answered yet
    schedule7: Schedule7 | None = None  # None: not answered yet
    schedule3: Schedule3 | None = None  # None: not answered yet
    schedule53: Schedule53 | None = None  # None: not answered yet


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
        {
            "shareholders",
            "schedule1",
            "schedule141",
            "schedule8",
            "schedule4",
            "schedule2",
            "schedule7",
            "schedule3",
            "schedule53",
        },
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
        "investment_income_over_50000_last_year",
        "specified_corporate_income",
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
        p.keys(
            where,
            sh,
            {"name", "kind"},
            {"common_shares_percent", "preferred_shares_percent"} | set(SHAREHOLDER_IDENTIFIERS),
        )
        if sh and not sh.keys() & {"common_shares_percent", "preferred_shares_percent"}:
            p.add(f"{where}: give common_shares_percent, preferred_shares_percent or both")
        kind = p.text(f"{where}.kind", sh.get("kind"))
        if kind and kind not in SHAREHOLDER_KINDS:
            p.add(f"{where}.kind must be one of {sorted(SHAREHOLDER_KINDS)}")
        given = sorted(sh.keys() & set(SHAREHOLDER_IDENTIFIERS))
        identifier_kind = identifier = None
        if len(given) > 1:
            p.add(f'{where}: "Provide only one number" (Schedule 50); found {given}')
        elif given:
            identifier_kind = given[0]
            identifier = p.text(f"{where}.{identifier_kind}", sh[identifier_kind]).replace(" ", "")
            pattern, kinds = SHAREHOLDER_IDENTIFIERS[identifier_kind]
            if identifier and not pattern.match(identifier):
                p.add(
                    f"{where}.{identifier_kind} {identifier!r} doesn't match Schedule 50's format"
                )
            if kind in SHAREHOLDER_KINDS and kind not in kinds:
                label = identifier_kind.replace("_", " ")
                p.add(f"{where}: a {label} isn't used for a shareholder of kind {kind!r}")
        shareholders.append(
            Shareholder(
                p.text(f"{where}.name", sh.get("name")),
                kind,
                p.percent(f"{where}.common_shares_percent", sh.get("common_shares_percent", 0)),
                p.percent(
                    f"{where}.preferred_shares_percent", sh.get("preferred_shares_percent", 0)
                ),
                identifier_kind,
                identifier,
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

    schedule141 = None
    if "schedule141" in raw:
        schedule141 = _schedule141(p, p.table("[schedule141]", raw["schedule141"]))
    schedule8 = None
    if "schedule8" in raw:
        schedule8 = _schedule8(p, p.table("[schedule8]", raw["schedule8"]), start, end)
    schedule4 = None
    if "schedule4" in raw:
        schedule4 = _schedule4(p, p.table("[schedule4]", raw["schedule4"]), start)
    schedule2 = None
    if "schedule2" in raw:
        schedule2 = _schedule2(p, p.table("[schedule2]", raw["schedule2"]), start)
    schedule7 = None
    if "schedule7" in raw:
        t = p.table("[schedule7]", raw["schedule7"])
        p.keys("[schedule7]", t, {"related_expenses"}, set())
        schedule7 = Schedule7(p.money("schedule7.related_expenses", t.get("related_expenses")))
        if schedule7.related_expenses < 0:
            p.add("schedule7.related_expenses must not be negative")
    schedule3 = None
    if "schedule3" in raw:
        schedule3 = _schedule3(p, p.table("[schedule3]", raw["schedule3"]))
    schedule53 = None
    if "schedule53" in raw:
        schedule53 = _schedule53(p, p.table("[schedule53]", raw["schedule53"]))
    if status.first_return:
        _first_return_checks(p, schedule2, schedule4, schedule8)

    if p.items or start is None or end is None:
        raise InputError(path, p.items)
    return ReturnFile(
        Corporation(name, business_number, jurisdiction),
        TaxYear(start, end),
        status,
        tuple(shareholders),
        tuple(adjustments),
        instalments,
        schedule141,
        schedule8,
        schedule4,
        schedule2,
        schedule7,
        schedule3,
        schedule53,
    )


def _first_return_checks(
    p: _Problems,
    schedule2: Schedule2 | None,
    schedule4: Schedule4 | None,
    schedule8: tuple[CcaClass, ...] | None,
) -> None:
    """A first return after incorporation has no earlier tax year to bring amounts from.

    (An amalgamated corporation's first return can; amalgamations aren't supported.)"""
    why = "a first return after incorporation has no earlier tax year"
    if schedule2 and schedule2.carried_forward:
        p.add(f"schedule2.carried_forward: {why}")
    if schedule4 and schedule4.losses:
        p.add(f"schedule4.non_capital_losses: {why}")
    for c in schedule8 or ():
        if c.opening_ucc != 0:
            p.add(
                f"schedule8 class {c.number}: opening_ucc must be 0 ({why}; property bought "
                "this year, including from a former business, goes in additions)"
            )


def read_opening_balances(path: Path, gifi: Mapping[str, GifiItem] | None = None) -> TrialBalance:
    """Parse ``opening-balances.csv``: the balance sheet at the start of a first return
    (Schedule 101), in the same format as ``trial-balance.csv`` but with balance sheet
    items (Schedule 100's codes) only."""
    gifi = gifi if gifi is not None else load_table()
    balances = read_trial_balance(path, gifi)
    wrong = sorted({a.gifi_code for a in balances.accounts if gifi[a.gifi_code].schedule != "100"})
    if wrong:
        raise InputError(
            path,
            [
                f"{code} {gifi[code].name} is not a balance sheet item: an opening balance "
                "sheet has no income or expenses"
                for code in wrong
            ],
        )
    return balances


def _apply(p: _Problems, where: str, value: Any) -> Decimal | None:
    """``apply = "maximum"`` (None) or an amount."""
    if value == "maximum":
        return None
    return p.money(where, value)


def _by_year(
    p: _Problems, where: str, value: Any, start: dt.date | None
) -> list[tuple[dt.date, Decimal]]:
    """Balances by year of origin: an array of tables with ``year_end`` and ``balance``,
    each year before this tax year starts and listed once. Sorted oldest first."""
    rows: list[tuple[dt.date, Decimal]] = []
    seen: set[dt.date] = set()
    for i, entry in enumerate(_list(p, where, value)):
        at = f"{where}[{i}]"
        row = p.table(at, entry)
        p.keys(at, row, {"year_end", "balance"}, set())
        year_end = p.date(f"{at}.year_end", row.get("year_end"))
        if year_end and start and year_end >= start:
            p.add(f"{at}.year_end must be before this tax year starts")
        if year_end in seen:
            p.add(f"{at}: year {year_end} appears twice")
        if year_end:
            seen.add(year_end)
        balance = p.money(f"{at}.balance", row.get("balance"), positive=True)
        rows.append((year_end or dt.date.min, balance))
    return sorted(rows)


_SCHEDULE3_KEYS = (
    "taxable_dividends_paid",
    "eligible_dividends_paid",
    "erdtoh_end_of_previous_year",
    "nerdtoh_end_of_previous_year",
    "erdtoh_refund_previous_year",
    "nerdtoh_refund_previous_year",
)


def _schedule3(p: _Problems, t: dict[str, Any]) -> Schedule3:
    p.keys("[schedule3]", t, set(_SCHEDULE3_KEYS), set())
    amounts = [p.money(f"schedule3.{k}", t.get(k)) for k in _SCHEDULE3_KEYS]
    for key, amount in zip(_SCHEDULE3_KEYS, amounts, strict=True):
        if amount < 0 and key != "nerdtoh_end_of_previous_year":
            p.add(f"schedule3.{key} must not be negative")
    if amounts[1] > amounts[0]:
        p.add("schedule3.eligible_dividends_paid can't be more than taxable_dividends_paid")
    return Schedule3(*amounts)


_SCHEDULE53_KEYS = (
    "grip_end_of_previous_year",
    "eligible_dividends_paid_previous_year",
    "excessive_designations_previous_year",
)


def _schedule53(p: _Problems, t: dict[str, Any]) -> Schedule53:
    p.keys("[schedule53]", t, set(_SCHEDULE53_KEYS), set())
    amounts = [p.money(f"schedule53.{k}", t.get(k)) for k in _SCHEDULE53_KEYS]
    for key, amount in zip(_SCHEDULE53_KEYS[1:], amounts[1:], strict=True):
        if amount < 0:
            p.add(f"schedule53.{key} must not be negative")
    if amounts[2] > amounts[1]:
        p.add(
            "schedule53.excessive_designations_previous_year can't be more than "
            "eligible_dividends_paid_previous_year"
        )
    return Schedule53(*amounts)


def _schedule2(p: _Problems, t: dict[str, Any], start: dt.date | None) -> Schedule2:
    p.keys("[schedule2]", t, {"donations_made", "apply"}, {"carried_forward"})
    made = p.money("schedule2.donations_made", t.get("donations_made"))
    apply = _apply(p, "schedule2.apply", t.get("apply"))
    rows = _by_year(p, "schedule2.carried_forward", t.get("carried_forward", []), start)
    return Schedule2(made, tuple(DonationBalance(y, b) for y, b in rows), apply)


def _schedule4(p: _Problems, t: dict[str, Any], start: dt.date | None) -> Schedule4:
    p.keys("[schedule4]", t, {"apply"}, {"non_capital_losses", "carryback"})
    apply = _apply(p, "schedule4.apply", t.get("apply"))
    rows = _by_year(p, "schedule4.non_capital_losses", t.get("non_capital_losses", []), start)
    carryback = _carryback(p, t.get("carryback", {}))
    return Schedule4(tuple(LossBalance(y, b) for y, b in rows), apply, carryback)


CARRYBACK_KEYS = ("first_previous_year", "second_previous_year", "third_previous_year")


def _carryback(p: _Problems, value: Any) -> tuple[Decimal, Decimal, Decimal]:
    """``[schedule4.carryback]``: amounts for lines 901, 902 and 903, each zero if left out."""
    t = p.table("[schedule4.carryback]", value)
    p.keys("[schedule4.carryback]", t, set(), set(CARRYBACK_KEYS))
    first, second, third = (
        p.money(f"schedule4.carryback.{key}", t[key]) if key in t else Decimal(0)
        for key in CARRYBACK_KEYS
    )
    return first, second, third


def _schedule8(
    p: _Problems, t: dict[str, Any], start: dt.date | None, end: dt.date | None
) -> tuple[CcaClass, ...]:
    p.keys("[schedule8]", t, {"classes"}, set())
    entries = t.get("classes", [])
    if not isinstance(entries, list):
        p.add("[[schedule8.classes]] must be an array of tables")
        return ()
    classes: list[CcaClass] = []
    seen: set[str] = set()
    for i, entry in enumerate(entries):
        where = f"schedule8.classes[{i}]"
        c = p.table(where, entry)
        p.keys(
            where,
            c,
            {"class", "opening_ucc", "property_remaining"},
            {"additions", "dispositions", "claim"},
        )
        number = p.text(f"{where}.class", c.get("class"))
        if number in seen:
            p.add(f"{where}: class {number} appears twice")
        seen.add(number)
        additions = []
        for j, a in enumerate(_list(p, f"{where}.additions", c.get("additions", []))):
            w = f"{where}.additions[{j}]"
            add = p.table(w, a)
            p.keys(
                w,
                add,
                {
                    "description",
                    "cost",
                    "acquired",
                    "available_for_use",
                    "incentive_conditions_met",
                },
                {"from_non_arms_length", "seller_owned_since"},
            )
            nal = p.flag(f"{w}.from_non_arms_length", add.get("from_non_arms_length", False))
            seller_since = None
            if "seller_owned_since" in add:
                seller_since = p.date(f"{w}.seller_owned_since", add["seller_owned_since"])
                if not nal:
                    p.add(f"{w}.seller_owned_since: only with from_non_arms_length = true")
            elif nal:
                p.add(
                    f"{w}.seller_owned_since is required with from_non_arms_length = true "
                    "(Regulations 1100(2.2)(f))"
                )
            acquired = p.date(f"{w}.acquired", add.get("acquired"))
            available = p.date(f"{w}.available_for_use", add.get("available_for_use"))
            if available and start and end and not start <= available <= end:
                p.add(
                    f"{w}.available_for_use must be in the tax year: Schedule 8 column 3 is "
                    '"Cost of acquisitions during the year (new property must be available '
                    'for use)"'
                )
            if acquired and available and available < acquired:
                p.add(f"{w}: available_for_use can't be before acquired")
            additions.append(
                Addition(
                    p.text(f"{w}.description", add.get("description")),
                    p.money(f"{w}.cost", add.get("cost"), positive=True),
                    acquired or dt.date.min,
                    available or dt.date.min,
                    p.flag(f"{w}.incentive_conditions_met", add.get("incentive_conditions_met")),
                    nal,
                    seller_since,
                )
            )
        dispositions = []
        for j, d in enumerate(_list(p, f"{where}.dispositions", c.get("dispositions", []))):
            w = f"{where}.dispositions[{j}]"
            disp = p.table(w, d)
            p.keys(w, disp, {"description", "proceeds"}, set())
            dispositions.append(
                Disposition(
                    p.text(f"{w}.description", disp.get("description")),
                    p.money(f"{w}.proceeds", disp.get("proceeds")),
                )
            )
        claim = None
        if "claim" in c:
            claim = p.money(f"{where}.claim", c["claim"])
        classes.append(
            CcaClass(
                number,
                p.money(f"{where}.opening_ucc", c.get("opening_ucc")),
                tuple(additions),
                tuple(dispositions),
                p.flag(f"{where}.property_remaining", c.get("property_remaining")),
                claim,
            )
        )
    return tuple(classes)


def _list(p: _Problems, where: str, value: Any) -> list[Any]:
    if not isinstance(value, list):
        p.add(f"{where} must be an array of tables")
        return []
    return value


def _schedule141(p: _Problems, t: dict[str, Any]) -> Schedule141:
    where = "[schedule141]"
    lists = {"involvement", "involvement_other", "reservation", "preparer", "preparer_other"}
    p.keys(
        where,
        t,
        {"person_identified", "involvement"} | set(SCH141_PART4),
        set(SCH141_PART1) | lists,
    )

    part1: dict[str, bool] = {}
    identified = p.flag("schedule141.person_identified", t.get("person_identified"))
    part1["person_identified"] = identified
    for key in ("has_accounting_designation", "connected_with_corporation"):
        if identified:
            # CRA: "If you answer yes to line 111 ..., you need to answer all the
            # questions in Part 1."
            if key not in t:
                p.add(f"schedule141.{key} is required when person_identified is true (line 111)")
            else:
                part1[key] = p.flag(f"schedule141.{key}", t[key])
        elif key in t:
            p.add(f"schedule141.{key}: leave it out when person_identified is false (line 111)")

    involvement = _choices(p, "schedule141.involvement", t.get("involvement"), SCH141_INVOLVEMENT)
    if not involvement:
        p.add('schedule141.involvement: RC4088 says to "Choose one or more" (Part 2)')
    involvement_other = _other_text(p, "involvement", t, involvement)

    reservation = None
    audit_or_review = {"auditor_report", "review_engagement_report"} & set(involvement)
    if audit_or_review:
        if "reservation" not in t:
            p.add(
                "schedule141.reservation (line 099) is required for an audit or review engagement"
            )
        else:
            reservation = p.flag("schedule141.reservation", t["reservation"])
    elif "reservation" in t:
        p.add("schedule141.reservation (line 099) applies only to an audit or review engagement")

    part4 = {k: p.flag(f"schedule141.{k}", t.get(k)) for k in SCH141_PART4}
    preparer = _choices(p, "schedule141.preparer", t.get("preparer", []), SCH141_PREPARER)
    preparer_other = _other_text(p, "preparer", t, preparer)
    return Schedule141(
        part1, involvement, involvement_other, reservation, part4, preparer, preparer_other
    )


def _choices(p: _Problems, where: str, value: Any, allowed: Mapping[str, str]) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        p.add(f"{where} must be a list of choices from {sorted(allowed)}")
        return ()
    for v in value:
        if v not in allowed:
            p.add(f"{where}: {v!r} is not one of {sorted(allowed)}")
    if len(set(value)) != len(value):
        p.add(f"{where} lists a choice twice")
    return tuple(v for v in dict.fromkeys(value) if v in allowed)


def _other_text(p: _Problems, name: str, t: Mapping[str, Any], chosen: tuple[str, ...]) -> str:
    key = f"{name}_other"
    if "other" in chosen:
        return p.text(f"schedule141.{key}", t.get(key))
    if key in t:
        p.add(f'schedule141.{key}: only with "other" in {name}')
    return ""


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
        (s.personal_services_business, "a personal services business is not supported"),
        (s.taxable_capital_over_10_million, "taxable capital over $10 million is not supported"),
        (
            s.investment_income_over_50000_last_year,
            "the passive income business limit reduction (investment income over $50,000 "
            "last year) is not supported yet",
        ),
        (
            s.specified_corporate_income,
            "specified corporate income (Schedule 7, Part 7) is not supported yet",
        ),
    ]:
        if wrong:
            problems.append(reason)
    if ret.schedule141 and ret.schedule141.part4["impairment_or_fair_value_changes"]:
        problems.append(
            "Schedule 141 line 200 is yes: the amounts on lines 210 to 236 are not supported yet"
        )
    return problems
