# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the GnuCash account hierarchy template of GIFI items (taxeroo.gnucash)."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from taxeroo.cli import main
from taxeroo.gifi import TEXT_CODES, is_computed, load_table
from taxeroo.gnucash import HIERARCHY, LEFT_OUT, NOT_ACCOUNTS, SPECIFIC_TYPES, accounts, template

ROOT = Path(__file__).resolve().parent.parent
COMMITTED = ROOT / "gnucash" / "acctchrt_gifi.gnucash-xea"
NS = {
    "gnc": "http://www.gnucash.org/XML/gnc",
    "act": "http://www.gnucash.org/XML/act",
    "gnc-act": "http://www.gnucash.org/XML/gnc-act",
    "cmdty": "http://www.gnucash.org/XML/cmdty",
    "slot": "http://www.gnucash.org/XML/slot",
}


def test_the_committed_file_is_up_to_date() -> None:
    """Regenerate with: taxeroo gnucash-template --out gnucash/acctchrt_gifi.gnucash-xea"""
    assert COMMITTED.read_text(encoding="utf-8") == template()


def test_the_file_has_gnucash_template_structure() -> None:
    root = ET.fromstring(template().encode("utf-8"))
    assert root.tag == "gnc-account-example"
    for tag in ("title", "short-description", "long-description", "exclude-from-select-all"):
        assert root.find(f"gnc-act:{tag}", NS) is not None, tag
    elements = root.findall("gnc:account", NS)
    assert all(a.get("version") == "2.0.0" for a in elements)
    first = elements[0]
    assert first.findtext("act:type", namespaces=NS) == "ROOT"
    assert first.find("act:parent", NS) is None
    ids = [a.findtext("act:id", namespaces=NS) for a in elements]
    assert len(ids) == len(set(ids))
    assert all(i is not None and len(i) == 32 for i in ids)
    for account in elements[1:]:
        assert account.findtext("act:parent", namespaces=NS) in ids
        assert account.findtext("act:commodity/cmdty:id", namespaces=NS) == "CAD"
        assert account.findtext("act:slots/slot/slot:key", namespaces=NS) == "placeholder"


def test_every_usable_gifi_item_is_an_account() -> None:
    """Each GIFI amount item a trial balance may use (not a total, net line or text field)
    in the included sections is an account coded with its GIFI number, and nothing else."""
    table = load_table()
    included = {s for _, _, sections in HIERARCHY for s in sections}
    assert included | set(LEFT_OUT) == {i.section for i in table.values()}
    usable = {
        c
        for c, i in table.items()
        if i.section in included
        and c not in TEXT_CODES
        and c not in NOT_ACCOUNTS
        and not is_computed(i)
    }
    leaves = [a for a in accounts() if a.code]
    assert {a.code for a in leaves} == usable
    assert all(a.name == table[a.code].name for a in leaves)
    assert len(leaves) == len(usable)


def test_names_are_unique_under_each_parent_and_types_follow_sections() -> None:
    all_accounts = accounts()
    counts = Counter((a.parent, a.name) for a in all_accounts)
    assert max(counts.values()) == 1
    kinds = {top: kind for top, kind, _ in HIERARCHY}
    for account in all_accounts:
        expected = SPECIFIC_TYPES.get(account.code, kinds[account.path.split(":")[0]])
        assert account.kind == expected
        assert account.placeholder is (account.code == "")


def test_the_command_writes_the_template(tmp_path: Path) -> None:
    out = tmp_path / "gifi.gnucash-xea"
    assert main(["gnucash-template", "--out", str(out)]) == 0
    assert out.read_text(encoding="utf-8") == template()
