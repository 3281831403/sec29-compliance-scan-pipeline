"""Intake for a baseline scan export.

One line is five ``,`` separated facts.  A line is taken whole or refused under
the first rule it broke, and a refused line never reaches the ledger.
"""

from __future__ import annotations

import re

from . import Meter, STATES

_GROUP = re.compile(r"^node-[a-z]{2,6}[0-9]{2}$")
_SUB = re.compile(r"^[A-Z]{2,4}-v[0-9]$")
_TAG = re.compile(r"^[0-9]\.[0-9]{1,2}\.[0-9]{1,2}$")


def read(lines, meter=None):
    """Split raw lines into records; returns ``(records, refused)``."""
    meter = Meter() if meter is None else meter
    records = []
    refused = {}

    def refuse(code):
        refused[code] = refused.get(code, 0) + 1

    for line in lines:
        meter.charge(3)
        parts = line.strip().split(",")
        if len(parts) != 5:
            refuse("shape")
            continue
        g, s, t, st, w_text = parts
        if not _GROUP.match(g):
            refuse("group")
            continue
        if not _SUB.match(s) or not _TAG.match(t):
            refuse("sub")
            continue
        if not w_text.isdigit():
            refuse("weight")
            continue
        w = int(w_text)
        if not 0 <= w <= 100:
            refuse("weight")
            continue
        if st not in STATES:
            refuse("state")
            continue
        meter.charge(2)
        records.append(
            {
                "id": len(records),
                "asset": g,
                "benchmark": s,
                "control": t,
                "status": st,
                "risk": w,
            }
        )
    return records, refused
