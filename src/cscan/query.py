"""Question screening and row assembly.

A question names one node, one status, a floor on worst risk and a cap on rows.
Screening is strict: exactly those four keys, the node shaped like the grammar,
a known status, a floor inside the documented span and a cap inside its own.  A
refused question is not a scan and moves nothing.

Only lines of the named status count.  The findings column is how many
controls the benchmark carries (its admitted lines for that node and status),
the worst column is the largest risk among them, and the permille column is
that count as the integer thousandth-share of all judged lines of that node and
status.  Benchmarks whose worst risk sits under the floor are dropped, and the
rest come out by worst risk, then findings, then benchmark; the cap is the
head of that ordering, so a two-row answer is always the head two of a longer
answer over the same question.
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
    """Assemble the rows for an already screened question.

    Work is billed at benchmark-block granularity against the packed ledger
    cells; a shelf hit returns the stored copy without billing anything.
    """
    meter = Meter() if meter is None else meter
    group = spec["asset"]
    state = spec["status"]
    floor = spec["floor"]
    limit = spec["limit"]
    key = (group, state, floor, limit)
    ready = shelf.fetch(key)
    if ready is not None:
        return ready

    gslot = index["cells"].get(group)
    gathered = []
    total = 0
    if gslot:
        for sub, sslot in gslot.items():
            block = sslot.get(state)
            if block is None:
                continue
            meter.charge(1)
            findings = 0
            worst = 0
            for entry in block.values():
                count, peak = entry
                findings += count
                if peak > worst:
                    worst = peak
            total += findings
            gathered.append((sub, findings, worst))

    rows = []
    for sub, findings, worst in gathered:
        if worst < floor:
            continue
        permille = 0 if total == 0 else findings * 1000 // total
        rows.append(
            {
                "benchmark": sub,
                "findings": findings,
                "worst": worst,
                "permille": permille,
            }
        )
    rows.sort(key=lambda row: (-row["worst"], -row["findings"], row["benchmark"]))
    if limit is not None:
        rows = rows[:limit]
    shelf.keep(key, rows)
    return rows
