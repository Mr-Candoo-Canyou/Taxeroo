# SPDX-License-Identifier: GPL-3.0-or-later
"""Read and validate ``t5.toml``: the payer, the calendar year and one entry per T5 slip
(docs/input-format.md, "t5.toml"). Every problem is reported at once, as for
``return.toml``.

Identification numbers (SINs, business numbers) aren't asked for: nothing here needs them,
and the CRA's T5 Web Forms ask for them directly.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from taxeroo.inputs import InputError, _Problems

FORMAT_VERSION = 1
#: T4015, chapter 4, "Box 23 – Recipient type".
RECIPIENT_TYPES = {
    1: "an individual",
    2: "a joint account (two or more individuals)",
    3: "a corporation",
    4: "an association, trust, club or partnership",
    5: "a government, government enterprise or international organization",
}
#: The payer's information-return (RZ) program account: 9 digits, RZ, 4 digits.
_RZ_ACCOUNT = re.compile(r"^(\d{9}) ?RZ ?(\d{4})$")
#: Gross-up and credit rates for dividends paid before this year weren't researched.
FIRST_YEAR = 2019


@dataclass(frozen=True)
class Slip:
    number: int  # 1, 2, ... in the order of t5.toml
    recipient_type: int  # RECIPIENT_TYPES
    name: str
    second_name: str | None  # the other holder of a joint account (type 2)
    other_dividends: Decimal  # box 10: actual dividends other than eligible dividends
    eligible_dividends: Decimal  # box 24: actual eligible dividends


@dataclass(frozen=True)
class T5Return:
    payer: str
    account: str  # normalized: 123456789RZ0001
    year: int
    slips: tuple[Slip, ...]


def read_t5(path: Path) -> T5Return:
    try:
        with path.open("rb") as f:
            raw = tomllib.load(f, parse_float=Decimal)
    except FileNotFoundError:
        raise InputError(path, ["file not found"]) from None
    except tomllib.TOMLDecodeError as e:
        raise InputError(path, [f"not valid TOML: {e}"]) from e

    p = _Problems()
    p.keys("file", raw, {"format_version", "payer", "slips"}, set())
    if raw.get("format_version", FORMAT_VERSION) != FORMAT_VERSION:
        p.add(f"format_version must be {FORMAT_VERSION}")

    payer = p.table("[payer]", raw.get("payer", {}))
    p.keys("[payer]", payer, {"name", "account", "year"}, set())
    name = p.text("payer.name", payer.get("name"))
    account = p.text("payer.account", payer.get("account"))
    match = _RZ_ACCOUNT.match(account)
    if account and not match:
        p.add("payer.account must be an RZ program account number such as 123456789RZ0001")
    year = payer.get("year")
    if isinstance(year, bool) or not isinstance(year, int) or not 2000 <= year <= 2100:
        p.add("payer.year must be a calendar year such as 2026")
        year = 0

    raw_slips = raw.get("slips", [])
    if not isinstance(raw_slips, list) or not raw_slips:
        p.add("[[slips]]: enter at least one slip")
        raw_slips = []
    slips = [_slip(p, i, value) for i, value in enumerate(raw_slips, start=1)]

    if p.items:
        raise InputError(path, p.items)
    return T5Return(
        name,
        f"{match.group(1)}RZ{match.group(2)}" if match else account,
        year,
        tuple(s for s in slips if s is not None),
    )


def _slip(p: _Problems, number: int, value: Any) -> Slip | None:
    where = f"slip {number}"
    t = p.table(f"[[slips]] {number}", value)
    if not t:
        return None
    p.keys(
        where,
        t,
        {"recipient_type", "name"},
        {"second_name", "other_dividends", "eligible_dividends"},
    )
    kind = t.get("recipient_type")
    if isinstance(kind, bool) or kind not in RECIPIENT_TYPES:
        p.add(f"{where}: recipient_type must be one of 1 to 5 (T4015, box 23)")
        kind = 0
    name = p.text(f"{where}: name", t.get("name"))
    second = None
    if "second_name" in t:
        second = p.text(f"{where}: second_name", t["second_name"])
        if kind != 2:
            p.add(f"{where}: second_name is only for a joint account (recipient_type 2)")
    elif kind == 2:
        p.add(f"{where}: a joint account (recipient_type 2) needs second_name")
    other = p.money(f"{where}: other_dividends", t.get("other_dividends", 0))
    eligible = p.money(f"{where}: eligible_dividends", t.get("eligible_dividends", 0))
    if other == 0 and eligible == 0:
        p.add(f"{where}: enter other_dividends, eligible_dividends or both")
    return Slip(number, kind, name, second, other, eligible)


def scope_problems(ret: T5Return) -> list[str]:
    """Reasons these slips are outside what Taxeroo can prepare yet."""
    problems = []
    if ret.year < FIRST_YEAR:
        problems.append(
            f"gross-up and dividend tax credit rates before {FIRST_YEAR} weren't researched "
            "(docs/research/t5.md)"
        )
    for slip in ret.slips:
        if slip.recipient_type == 4:
            problems.append(
                f"slip {slip.number} (recipient type 4): boxes 11, 12, 25 and 26 are only for "
                '"individuals resident in Canada (other than a trust that is a registered '
                'charity)", so whether they apply to a trust, club, association or '
                "partnership needs a decision Taxeroo doesn't make yet"
            )
    return problems
