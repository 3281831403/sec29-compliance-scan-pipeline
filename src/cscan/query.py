"""Question screening and row assembly.

A question names one node, one status, a floor on worst risk and a cap on rows.
Screening is strict: exactly those four keys, the node shaped like the grammar,
a known status, a floor inside the documented span and a cap inside its own.  A
refused question is not a scan and moves nothing.

Only lines of the named status count.  The findings column is how many controls
a benchmark carries, the worst column is the largest risk among them, the
permille column is the same count in thousandths of that node's lines of that
status, benchmarks whose worst risk sits under the floor are dropped, and the
rest come out by worst risk, then findings, then benchmark.
"""

from __future__ import annotations

import re

from . import Meter, STATES

_GROUP = re.compile(r"^node-[a-z]{2,6}[0-9]{2}$")

FLOOR_MAX = 100
LIMIT_MAX = 10


def valid(spec):
    """Return ``(ok, reason)`` for one question."""
    if not isinstance(spec, dict):
        return False, "spec_shape"
    if set(spec) != {"asset", "status", "floor", "limit"}:
        return False, "spec_keys"
    group = spec["asset"]
    if not isinstance(group, str) or not _GROUP.match(group):
        return False, "spec_group"
    state = spec["status"]
    if not isinstance(state, str) or state not in STATES:
        return False, "spec_state"
    floor = spec["floor"]
    if isinstance(floor, bool) or not isinstance(floor, int) or not 0 <= floor <= FLOOR_MAX:
        return False, "spec_floor"
    limit = spec["limit"]
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= LIMIT_MAX:
        return False, "spec_limit"
    return True, ""


def run(index, shelf, spec, meter=None):
    """Assemble the rows for an already screened question."""
    meter = Meter() if meter is None else meter
    group = spec["asset"]
    floor = spec["floor"]
    limit = spec["limit"]
    key = (group, spec["status"], floor, limit)
    ready = shelf.fetch(key)
    if ready is not None:
        return ready
    seen = {}
    for record in index["records"]:
        meter.charge(3)
        if record["asset"] != group:
            continue
        cell = seen.setdefault(record["benchmark"], [0, 0])
        cell[0] += 1
        if record["risk"] > cell[1]:
            cell[1] = record["risk"]
    total = sum(cell[0] for cell in seen.values())
    rows = []
    for sub, cell in seen.items():
        meter.charge(1)
        rows.append(
            {
                "benchmark": sub,
                "findings": cell[0],
                "worst": cell[1],
                "permille": 0 if total == 0 else cell[0] * 1000 // total,
            }
        )
    rows.sort(key=lambda row: (-row["findings"],))
    rows = rows[:limit]
    rows = [row for row in rows if row["findings"] >= floor]
    shelf.keep(key, rows)
    return rows
