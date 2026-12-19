# SPDX-License-Identifier: GPL-3.0-or-later
"""A GnuCash account hierarchy template (``.gnucash-xea``) whose accounts are the GIFI items,
each with its GIFI code as the GnuCash account code, built from Taxeroo's cited GIFI table
(``data/gifi/``, RC4088 Rev. 23, Appendix A).

The file format follows GnuCash's own templates and its account reader (sources in
``gnucash/README.md``): a ``gnc-account-example`` root element with GnuCash's XML
namespaces, ``gnc-act:`` header elements, a ROOT account, and ``gnc:account`` elements with
``act:name``, ``act:id``, ``act:type``, ``act:commodity``, ``act:code``, ``act:description``,
``act:parent`` and a ``placeholder`` slot. It is written from scratch; no GnuCash file is
copied.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from xml.sax.saxutils import escape

from taxeroo.gifi import TEXT_CODES, GifiItem, is_computed, load_table

#: The five top-level accounts and the GIFI sections under each, in order.
HIERARCHY: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "Assets",
        "ASSET",
        (
            "Current assets",
            "Capital assets",
            "Long-term assets",
            "Assets held in trust and total assets",
        ),
    ),
    ("Liabilities", "LIABILITY", ("Current liabilities", "Long-term liabilities")),
    ("Equity", "EQUITY", ("Shareholder equity", "Retained earnings")),
    ("Income", "INCOME", ("Revenue", "Farming revenue")),
    (
        "Expenses",
        "EXPENSE",
        (
            "Cost of sales",
            "Operating expenses",
            "Farming expenses",
            "Net income, extraordinary items and income taxes",
        ),
    ),
)

#: Sections left out: partners' capital (partnerships, not corporations), other
#: comprehensive income (not an income statement account in GnuCash's sense), and the text
#: fields 0001 to 0003.
LEFT_OUT = ("Partners' capital", "Other comprehensive income", "Income statement information")

#: Items that aren't accounts: 3680 "Net income/loss" is the year's income statement result,
#: which Taxeroo works out from the revenue and expense accounts (data/gifi/README.md).
NOT_ACCOUNTS = frozenset({"3680"})

#: GnuCash account types more specific than the section's, for the accounts its business
#: features and reconciliation expect: cash, bank deposits, trade receivables and payables.
SPECIFIC_TYPES = {"1001": "CASH", "1002": "BANK", "1062": "RECEIVABLE", "2621": "PAYABLE"}

_NAMESPACES = (
    "gnc",
    "gnc-act",
    "act",
    "book",
    "cd",
    "cmdty",
    "price",
    "slot",
    "split",
    "sx",
    "trn",
    "ts",
    "fs",
    "bgt",
    "recurrence",
    "lot",
    "cust",
    "job",
    "addr",
    "owner",
    "taxtable",
    "tte",
    "employee",
    "order",
    "billterm",
    "bt-days",
    "bt-prox",
    "invoice",
    "entry",
    "vendor",
)

TITLE = "Canadian corporation: GIFI chart of accounts"
SHORT = "Every GIFI item a corporation's books can use, each coded with its GIFI number."
LONG = (
    "Accounts for each item of the General Index of Financial Information (GIFI) that a "
    "corporation's balance sheet and income statement can use, from RC4088 Rev. 23, Appendix "
    "A, grouped by GIFI section. Each account's code is its GIFI code, so the books map "
    "straight to Schedules 100 and 125 of the T2 return. Totals and net lines are left out, "
    "because they are calculated from the other items. Delete the accounts you don't need. "
    "Made by Taxeroo (https://github.com/Mr-Candoo-Canyou/Taxeroo); not tax advice."
)


@dataclass(frozen=True)
class Account:
    path: str  # "Assets:Current assets:Cash", unique
    name: str
    kind: str  # GnuCash account type
    code: str  # "" for placeholders
    description: str
    parent: str | None  # parent path, None for top-level accounts under ROOT
    placeholder: bool

    @property
    def guid(self) -> str:
        return _guid(self.path)


def _guid(path: str) -> str:
    """A stable 32-hex identifier, so the generated file doesn't change between runs."""
    return uuid.uuid5(uuid.NAMESPACE_URL, f"taxeroo:gnucash-gifi:{path}").hex


def accounts(table: dict[str, GifiItem] | None = None) -> list[Account]:
    """The template's accounts below ROOT, in file order (parents before children)."""
    items = table if table is not None else load_table()
    out: list[Account] = []
    for top, kind, sections in HIERARCHY:
        out.append(Account(top, top, kind, "", top, None, True))
        for section in sections:
            section_path = f"{top}:{section}"
            out.append(Account(section_path, section, kind, "", section, top, True))
            for item in sorted(items.values(), key=lambda i: i.code):
                if (
                    item.section != section
                    or item.code in TEXT_CODES
                    or item.code in NOT_ACCOUNTS
                    or is_computed(item)
                ):
                    continue
                out.append(
                    Account(
                        f"{section_path}:{item.code}",
                        item.name,
                        SPECIFIC_TYPES.get(item.code, kind),
                        item.code,
                        f"GIFI {item.code}",
                        section_path,
                        False,
                    )
                )
    return out


def template(table: dict[str, GifiItem] | None = None) -> str:
    """The ``.gnucash-xea`` file's text."""
    root = _guid("ROOT")
    xmlns = "\n".join(f'     xmlns:{n}="http://www.gnucash.org/XML/{n}"' for n in _NAMESPACES)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        "<!-- SPDX-License-Identifier: GPL-3.0-or-later -->",
        "<!-- Generated by Taxeroo from data/gifi/ (RC4088 Rev. 23, Appendix A). "
        "Regenerate with: taxeroo gnucash-template -->",
        f"<gnc-account-example\n{xmlns}>",
        f"  <gnc-act:title>{escape(TITLE)}</gnc-act:title>",
        f"  <gnc-act:short-description>{escape(SHORT)}</gnc-act:short-description>",
        f"  <gnc-act:long-description>{escape(LONG)}</gnc-act:long-description>",
        "  <gnc-act:exclude-from-select-all>1</gnc-act:exclude-from-select-all>",
        '  <gnc:account version="2.0.0">',
        "    <act:name>Root Account</act:name>",
        f'    <act:id type="new">{root}</act:id>',
        "    <act:type>ROOT</act:type>",
        "    <act:commodity-scu>0</act:commodity-scu>",
        "  </gnc:account>",
    ]
    for account in accounts(table):
        parent = _guid(account.parent) if account.parent else root
        lines += [
            '  <gnc:account version="2.0.0">',
            f"    <act:name>{escape(account.name)}</act:name>",
            f'    <act:id type="new">{account.guid}</act:id>',
            f"    <act:type>{account.kind}</act:type>",
            "    <act:commodity>",
            "      <cmdty:space>ISO4217</cmdty:space>",
            "      <cmdty:id>CAD</cmdty:id>",
            "    </act:commodity>",
            "    <act:commodity-scu>100</act:commodity-scu>",
        ]
        if account.code:
            lines.append(f"    <act:code>{account.code}</act:code>")
        lines += [
            f"    <act:description>{escape(account.description)}</act:description>",
            "    <act:slots>",
            "      <slot>",
            "        <slot:key>placeholder</slot:key>",
            f'        <slot:value type="string">{str(account.placeholder).lower()}</slot:value>',
            "      </slot>",
            "    </act:slots>",
            f'    <act:parent type="new">{parent}</act:parent>',
            "  </gnc:account>",
        ]
    lines.append("</gnc-account-example>")
    return "\n".join(lines) + "\n"
