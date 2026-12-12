"""Batch summary.

Twelve fixed keys and nothing else: what was kept, what was dropped and why,
how many rows and nodes the batch covers, the two request counters, the two
store counters, the status split, the riskiest nodes and a version.  The text
form is the same document with sorted keys and carries no clock, so two passes
over one batch render one line-for-line identical document.
"""

from __future__ import annotations

import json

from . import STATES


def _leaders(index, state, count=3):
    totals = index["totals"]
    ranked = sorted(
        ((group, counts.get(state, 0)) for group, counts in totals.items()),
        key=lambda item: (-item[1], item[0]),
    )
    return [group for group, value in ranked[:count] if value]


def build(state):
    """Collect the counters for one batch."""
    stats = state["stats"]
    store = state["shelf"].stats()
    index = state["index"]
    split = {}
    for record in index["records"]:
        split[record["status"]] = split.get(record["status"], 0) + 1
    for name in STATES:
        split.setdefault(name, 0)
    return {
        "kept": int(stats.get("seen", 0)),
        "dropped": int(stats.get("rejected", 0)),
        "drop_codes": dict(sorted(stats.get("reject_reasons", {}).items())),
        "rows": int(stats.get("accepted", 0)),
        "assets": len(index["groups"]),
        "asked": int(stats.get("requests", 0)),
        "answered": int(stats.get("served", 0)),
        "hits": int(store["hits"]),
        "misses": int(store["misses"]),
        "status_split": split,
        "top_assets": _leaders(index, STATES[0]),
        "version": "1",
    }


def render(report):
    """Render a summary as text."""
    return json.dumps(report, indent=1, sort_keys=True)
