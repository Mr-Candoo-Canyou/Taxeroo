# SPDX-License-Identifier: GPL-3.0-or-later
"""Schedule 7's active business income, for T2 line 400.

The Schedule 7 form couldn't be read (docs/research/t2-lines.md, section 3), so for the MVP
profile, a CCPC whose only income is active business income carried on in Canada, line 400
is taken to be the whole of its net income for tax purposes. Any sign of other income in
the GIFI stops the calculation as unsupported rather than letting the assumption pass.
"""

from __future__ import annotations

from decimal import Decimal

from taxeroo.engine import Context, RuleSet
from taxeroo.t2.sources import t4012

#: GIFI revenue items that are investment or property income, or income from other
#: entities: interest and dividends (8090 to 8103), rental (8140 to 8142), realized gains
#: (8210 to 8212) and income from subsidiaries, divisions, joint ventures and partnerships
#: (8232 to 8235).
NON_ACTIVE_GIFI = tuple(
    f"{c}"
    for span in ((8090, 8103), (8140, 8142), (8210, 8212), (8232, 8235))
    for c in range(span[0], span[1] + 1)
)


def register(rules: RuleSet) -> None:
    @rules.rule(
        "t2.line_400",
        "Income from active business carried on in Canada",
        sources=[
            t4012(
                4,
                "Line 400",
                "On line 400, enter the total active business income you calculated on Schedule 7.",
            )
        ],
        basis="inferred",
        note="MVP profile only: with no investment, property or partnership income, active "
        "business income is taken as net income for tax purposes (line 300), and as nil "
        "when that is a loss. Schedule 7's own calculation hasn't been read.",
    )
    def line_400(ctx: Context) -> Decimal:
        found = [c for c in NON_ACTIVE_GIFI if ctx.has_input(f"gifi.{c}")]
        found = [c for c in found if ctx.input(f"gifi.{c}") != 0]
        if found:
            ctx.unsupported(
                f"GIFI {', '.join(found)}: income other than active business income needs "
                "Schedule 7, which isn't supported yet"
            )
        return max(ctx.amount("t2.line_300"), Decimal(0))
