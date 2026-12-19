# SPDX-License-Identifier: GPL-3.0-or-later
"""Collect every T2 rule into one :class:`~taxeroo.engine.RuleSet`."""

from __future__ import annotations

from taxeroo.engine import RuleSet
from taxeroo.t2 import (
    grip,
    jurisdictions,
    ontario,
    part1,
    rdtoh,
    schedule1,
    schedule2,
    schedule4,
    schedule7,
    schedule8,
    summary,
    territories,
)


def ruleset() -> RuleSet:
    """Every T2 rule Taxeroo has so far."""
    rules = RuleSet()
    for module in (
        schedule8,
        schedule1,
        schedule2,
        schedule4,
        schedule7,
        part1,
        rdtoh,
        grip,
        territories,
        ontario,
        jurisdictions,
        summary,
    ):
        module.register(rules)
    return rules
