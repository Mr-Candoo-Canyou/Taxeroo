# SPDX-License-Identifier: GPL-3.0-or-later
"""Command line: ``taxeroo prepare RETURN_DIR [--out DIR] [--set KEY=VALUE ...]``,
``taxeroo gst-hst DIR`` and ``taxeroo t5 DIR`` (GST/HST returns and T5 dividend slips, from
``DIR/gst-hst.toml`` and ``DIR/t5.toml``), and ``taxeroo gnucash-template [--out FILE]``, which
writes a GnuCash account hierarchy template of the GIFI items (``taxeroo.gnucash``).

``RETURN_DIR`` holds ``return.toml`` and ``trial-balance.csv`` (docs/input-format.md). The
worksheet (``worksheet.html``) and the results (``results.json``) are written to ``--out``,
by default ``RETURN_DIR/out``. ``--set KEY=VALUE`` adds or overrides a fact the rules read
(see ``taxeroo.t2.facts``), for trying alternatives.
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from taxeroo import gnucash
from taxeroo.gifi_statements import UnsupportedItems
from taxeroo.inputs import InputError
from taxeroo.prepare import prepare
from taxeroo.render import money, to_json, value_state, worksheet_html


def _fact(text: str) -> tuple[str, object]:
    key, sep, raw = text.partition("=")
    if not sep or not key:
        raise argparse.ArgumentTypeError(f"expected KEY=VALUE, not {text!r}")
    value: object
    if raw in {"true", "false"}:
        value = raw == "true"
    else:
        try:
            value = Decimal(raw)
        except InvalidOperation:
            value = raw
    return key, value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="taxeroo", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("prepare", help="prepare a return and write the worksheet and JSON")
    run.add_argument("return_dir", type=Path)
    run.add_argument("--out", type=Path)
    run.add_argument("--set", dest="facts", type=_fact, action="append", default=[])
    gst = sub.add_parser("gst-hst", help="prepare a GST/HST return from DIR/gst-hst.toml")
    gst.add_argument("dir", type=Path)
    gst.add_argument("--out", type=Path)
    t5 = sub.add_parser("t5", help="prepare T5 dividend slips from DIR/t5.toml")
    t5.add_argument("dir", type=Path)
    t5.add_argument("--out", type=Path)
    xea = sub.add_parser("gnucash-template", help="write a GnuCash chart of accounts of GIFI items")
    xea.add_argument("--out", type=Path, default=Path("acctchrt_gifi.gnucash-xea"))
    args = parser.parse_args(argv)

    if args.command == "gst-hst":
        return _gst_hst(args.dir, args.out)
    if args.command == "t5":
        return _t5(args.dir, args.out)
    if args.command == "gnucash-template":
        args.out.write_text(gnucash.template(), encoding="utf-8")
        print(f"Wrote {args.out}")
        return 0

    folder: Path = args.return_dir
    try:
        opening = folder / "opening-balances.csv"
        prepared = prepare(
            folder / "return.toml",
            folder / "trial-balance.csv",
            opening_balances_file=opening if opening.exists() else None,
            extra_facts=dict(args.facts),
        )
    except InputError as e:
        print(f"{e.path}:", file=sys.stderr)
        for problem in e.problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    except UnsupportedItems as e:
        print("The trial balance uses items Taxeroo can't handle yet:", file=sys.stderr)
        for problem in e.problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    out: Path = args.out or folder / "out"
    out.mkdir(parents=True, exist_ok=True)
    (out / "worksheet.html").write_text(worksheet_html(prepared), encoding="utf-8")
    (out / "results.json").write_text(
        json.dumps(to_json(prepared), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    for line in prepared.t2:
        state, text = value_state(line.entry.value)
        shown = money(Decimal(text)) if state == "amount" else f"[{state}] {text}"
        print(f"{line.label:>11}  {line.entry.description:<62} {shown}")
    for item in prepared.scope_problems:
        print(f"Outside the MVP profile: {item}")
    if prepared.missing_inputs:
        print("Missing inputs: " + ", ".join(prepared.missing_inputs))
    for item in prepared.notices:
        print(f"Note: {item}")
    print(f"Wrote {out / 'worksheet.html'} and {out / 'results.json'}")
    return 0


def _gst_hst(folder: Path, out: Path | None) -> int:
    """``taxeroo gst-hst DIR``: the GST/HST worksheet and JSON for DIR/gst-hst.toml."""
    from taxeroo.gst.prepare import prepare_gst
    from taxeroo.gst.prepare import to_json as gst_json
    from taxeroo.gst.prepare import worksheet_html as gst_html

    try:
        prepared = prepare_gst(folder / "gst-hst.toml")
    except InputError as e:
        print(f"{e.path}:", file=sys.stderr)
        for problem in e.problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    target = out or folder / "out"
    target.mkdir(parents=True, exist_ok=True)
    (target / "gst-hst.html").write_text(gst_html(prepared), encoding="utf-8")
    (target / "gst-hst.json").write_text(
        json.dumps(gst_json(prepared), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    for line in prepared.lines:
        state, text = value_state(line.entry.value)
        shown = money(Decimal(text)) if state == "amount" else f"[{state}] {text}"
        print(f"{line.label:>6}  {line.entry.description:<55} {shown}")
    for item in (*prepared.scope_problems, *prepared.warnings):
        print(f"Note: {item}")
    print(f"Wrote {target / 'gst-hst.html'} and {target / 'gst-hst.json'}")
    return 0


def _t5(folder: Path, out: Path | None) -> int:
    """``taxeroo t5 DIR``: the T5 worksheet and JSON for DIR/t5.toml."""
    from taxeroo.t5.prepare import prepare_t5
    from taxeroo.t5.prepare import to_json as t5_json
    from taxeroo.t5.prepare import worksheet_html as t5_html

    try:
        prepared = prepare_t5(folder / "t5.toml")
    except InputError as e:
        print(f"{e.path}:", file=sys.stderr)
        for problem in e.problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    target = out or folder / "out"
    target.mkdir(parents=True, exist_ok=True)
    (target / "t5.html").write_text(t5_html(prepared), encoding="utf-8")
    (target / "t5.json").write_text(
        json.dumps(t5_json(prepared), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    for line in prepared.summary:
        state, text = value_state(line.entry.value)
        if state != "amount":
            shown = f"[{state}] {text}"
        elif line.label == "31":
            shown = text
        else:
            shown = money(Decimal(text))
        print(f"{line.label:>4}  {line.entry.description:<65} {shown}")
    for item in (*prepared.scope_problems, *prepared.warnings):
        print(f"Note: {item}")
    print(f"File by {prepared.due}. Wrote {target / 't5.html'} and {target / 't5.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
