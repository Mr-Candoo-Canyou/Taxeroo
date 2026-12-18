# SPDX-License-Identifier: GPL-3.0-or-later
"""Schedule 1, Net Income (Loss) for Income Tax Purposes, and T2 line 300.

Line numbers and labels are from the Schedule 1 form, T2 SCH 1 E (19) (see
:data:`taxeroo.t2.sources.SCH1_EDITION`). The form's flow: amount A (GIFI 9999) plus the
additions on lines 101 to 199 (total, line 500) gives amount B; B minus the deductions on
lines 401 to 499 (total, line 510) gives amount C, which goes on line 300 of the T2.

The MVP covers the additions and deductions an active-business CCPC usually has
(docs/research/t2-lines.md, section 2). Everything else goes through the user's "other
additions" and "other deductions" (lines 296 and 396).
"""

from __future__ import annotations

from decimal import Decimal

from taxeroo.engine import Context, RuleSet
from taxeroo.t2.schedule2 import sch2
from taxeroo.t2.sources import rc4088, sch1, t4012

ADDITIONS = ("101", "102", "104", "106", "107", "112", "120", "121", "199")
DEDUCTIONS = ("403", "404", "499")


def _gifi(ctx: Context, *codes: str) -> Decimal:
    """Sum of GIFI amounts; an item the statements don't report counts as nil."""
    total = Decimal(0)
    for code in codes:
        if ctx.has_input(f"gifi.{code}"):
            total += _fact(ctx, f"gifi.{code}")
    return total


def _fact(ctx: Context, key: str) -> Decimal:
    value = ctx.input(key)
    if not isinstance(value, Decimal):
        raise TypeError(f"{key} must be a Decimal")
    return value


def register(rules: RuleSet) -> None:
    @rules.rule(
        "sch1.amount_a",
        "Net income (loss) after taxes and extraordinary items",
        sources=[
            sch1(
                "page 1, amount A",
                "Net income (loss) after taxes and extraordinary items from line 9999 of "
                "Schedule 125.",
            )
        ],
    )
    def amount_a(ctx: Context) -> Decimal:
        return _fact(ctx, "gifi.9999")

    @rules.rule(
        "sch1.line_101",
        "Provision for income taxes – current",
        sources=[
            sch1("line 101", "Provision for income taxes – current"),
            rc4088("item 9990", "Current income taxes (corporations only)"),
        ],
        basis="inferred",
        note="Taken from GIFI 9990, Current income taxes; the form doesn't name the GIFI item.",
    )
    def line_101(ctx: Context) -> Decimal:
        return _gifi(ctx, "9990")

    @rules.rule(
        "sch1.line_102",
        "Provision for income taxes – deferred",
        sources=[
            sch1("line 102", "Provision for income taxes – deferred"),
            rc4088("item 9995", "Future (deferred) income tax provision (corporations only)"),
        ],
        basis="inferred",
        note="Taken from GIFI 9995; the form doesn't name the GIFI item.",
    )
    def line_102(ctx: Context) -> Decimal:
        return _gifi(ctx, "9995")

    @rules.rule(
        "sch1.line_104",
        "Amortization of tangible assets",
        sources=[
            sch1("line 104", "Amortization of tangible assets"),
            rc4088("items 8670 and 8459", "Amortization of tangible assets"),
        ],
        basis="inferred",
        note="GIFI 8670 (operating expenses) plus 8459, Direct cost amortization of tangible "
        "assets (cost of sales); the form doesn't name the GIFI items.",
    )
    def line_104(ctx: Context) -> Decimal:
        return _gifi(ctx, "8670", "8459")

    @rules.rule(
        "sch1.line_106",
        "Amortization of intangible assets",
        sources=[
            sch1("line 106", "Amortization of intangible assets"),
            rc4088("item 8570", "Amortization of intangible assets"),
        ],
        basis="inferred",
        note="Taken from GIFI 8570; the form doesn't name the GIFI item.",
    )
    def line_106(ctx: Context) -> Decimal:
        return _gifi(ctx, "8570")

    @rules.rule(
        "sch1.line_107",
        "Recapture of capital cost allowance from Schedule 8",
        sources=[sch1("line 107", "Recapture of capital cost allowance from Schedule 8")],
    )
    def line_107(ctx: Context) -> Decimal:
        return ctx.amount("sch8.recapture")

    @rules.rule(
        "sch1.line_112",
        "Charitable donations and gifts from Schedule 2",
        sources=[
            sch1("line 112", "Charitable donations and gifts from Schedule 2"),
            sch2(
                "Part 1, line 210",
                "(include this amount on line 112 of Schedule 1, Net Income (Loss) for Income "
                "Tax Purposes)",
            ),
            t4012(
                3,
                "Schedule 1",
                "Charitable donations are deducted (afterward) from net income for tax purposes "
                "to arrive at taxable income.",
            ),
        ],
        note="Schedule 2, line 210. This assumes the books deducted those gifts (usually GIFI "
        "8522, Donations). With donations in the books and no [schedule2], it is missing input.",
    )
    def line_112(ctx: Context) -> Decimal:
        if ctx.has_input("schedule2") or _gifi(ctx, "8522"):
            return ctx.amount("sch2.line_210")
        return Decimal(0)

    @rules.rule(
        "sch1.line_120",
        "Non-deductible club dues and fees",
        sources=[sch1("line 120", "Non-deductible club dues and fees")],
        note="The amount the user enters as club_dues in return.toml.",
    )
    def line_120(ctx: Context) -> Decimal:
        if ctx.has_input("schedule1.club_dues"):
            return _fact(ctx, "schedule1.club_dues")
        return Decimal(0)

    @rules.rule(
        "sch1.line_121",
        "Non-deductible meals and entertainment expenses",
        sources=[
            sch1("line 121", "Non-deductible meals and entertainment expenses"),
            t4012(
                3,
                "Schedule 1",
                "The deductible portion of expenses you incurred for food, beverages, and "
                "entertainment is only 50%",
            ),
        ],
    )
    def line_121(ctx: Context) -> Decimal:
        if ctx.has_input("schedule1.meals_and_entertainment"):
            return _fact(ctx, "schedule1.meals_and_entertainment") * Decimal("0.5")
        if _gifi(ctx, "8523"):
            # The books show meals and entertainment (GIFI 8523) but the user hasn't said
            # how much is subject to the 50% limit: ask rather than guess.
            return _fact(ctx, "schedule1.meals_and_entertainment")
        return Decimal(0)

    @rules.rule(
        "sch1.line_199",
        "Amount D: other additions (lines 201 to 249 and 296)",
        sources=[
            sch1("page 2, amount D", "Enter amount D on line 199 on page 1."),
            t4012(3, "Schedule 1", "Other additions"),
        ],
        note="Only line 296, the user's other additions, in the MVP.",
    )
    def line_199(ctx: Context) -> Decimal:
        if ctx.has_input("schedule1.other_additions"):
            return _fact(ctx, "schedule1.other_additions")
        return Decimal(0)

    @rules.rule(
        "sch1.line_500",
        "Total additions (lines 101 to 199)",
        sources=[sch1("line 500", "Total (lines 101 to 199)")],
    )
    def line_500(ctx: Context) -> Decimal:
        return sum(ctx.amounts(*(f"sch1.line_{n}" for n in ADDITIONS)), Decimal(0))

    @rules.rule(
        "sch1.amount_b",
        "Amount A plus line 500",
        sources=[sch1("page 2, amount B", "Amount A plus line 500")],
    )
    def amount_b(ctx: Context) -> Decimal:
        a, line_500 = ctx.amounts("sch1.amount_a", "sch1.line_500")
        return a + line_500

    @rules.rule(
        "sch1.line_403",
        "Capital cost allowance from Schedule 8",
        sources=[sch1("line 403", "Capital cost allowance from Schedule 8")],
    )
    def line_403(ctx: Context) -> Decimal:
        return ctx.amount("sch8.cca")

    @rules.rule(
        "sch1.line_404",
        "Terminal loss from Schedule 8",
        sources=[sch1("line 404", "Terminal loss from Schedule 8")],
    )
    def line_404(ctx: Context) -> Decimal:
        return ctx.amount("sch8.terminal_loss")

    @rules.rule(
        "sch1.line_499",
        "Amount E: other deductions (lines 300 to 349 and 396)",
        sources=[
            sch1("page 3, amount E", "Enter amount E at line 499 on page 2."),
            t4012(3, "Schedule 1", "Other deductions"),
        ],
        note="Only line 396, the user's other deductions, in the MVP.",
    )
    def line_499(ctx: Context) -> Decimal:
        if ctx.has_input("schedule1.other_deductions"):
            return _fact(ctx, "schedule1.other_deductions")
        return Decimal(0)

    @rules.rule(
        "sch1.line_510",
        "Total deductions (lines 401 to 499)",
        sources=[sch1("line 510", "Total (lines 401 to 499)")],
    )
    def line_510(ctx: Context) -> Decimal:
        return sum(ctx.amounts(*(f"sch1.line_{n}" for n in DEDUCTIONS)), Decimal(0))

    @rules.rule(
        "sch1.amount_c",
        "Net income (loss) for income tax purposes",
        sources=[
            sch1(
                "page 2, amount C",
                "Net income (loss) for income tax purposes (amount B minus line 510)",
            )
        ],
    )
    def amount_c(ctx: Context) -> Decimal:
        b, line_510 = ctx.amounts("sch1.amount_b", "sch1.line_510")
        return b - line_510

    @rules.rule(
        "t2.line_300",
        "Net income or (loss) for income tax purposes",
        sources=[
            sch1("page 2", "Enter amount C on line 300 on page 3 of the T2 return."),
            t4012(3, "Line 300", "Line 300 – Net income or (loss) for income tax purposes"),
        ],
    )
    def line_300(ctx: Context) -> Decimal:
        return ctx.amount("sch1.amount_c")
