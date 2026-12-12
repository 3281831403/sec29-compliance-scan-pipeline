"""Grouped scan ledger over the admitted lines.

A question starts at one node, so the ledger keeps that node's benchmarks and,
under each benchmark, a per status block: one tally and one worst risk per
control number.  Node totals come out of the same pass.  The packed form keeps
only integer positions and its bytes are a function of the batch alone.
"""

from __future__ import annotations

import json

from . import Meter, STATES

_MAGIC = "CSL2"


def build(records, meter=None):
    """Fold admitted lines into per group, per sub, per state tallies."""
    meter = Meter() if meter is None else meter
    cells = {}
    totals = {}
    for record in records:
        meter.charge(1)
        group = record["asset"]
        sub = record["benchmark"]
        state = record["status"]
        tag = record["control"]
        weight = record["risk"]

        gslot = cells.get(group)
        if gslot is None:
            meter.charge(1)
            gslot = {}
            cells[group] = gslot
        sslot = gslot.get(sub)
        if sslot is None:
            meter.charge(1)
            sslot = {}
            gslot[sub] = sslot
        block = sslot.get(state)
        if block is None:
            meter.charge(1)
            block = {}
            sslot[state] = block
        entry = block.get(tag)
        if entry is None:
            meter.charge(1)
            entry = [0, 0]
            block[tag] = entry
        entry[0] += 1
        if weight > entry[1]:
            entry[1] = weight

        group_totals = totals.get(group)
        if group_totals is None:
            group_totals = {}
            totals[group] = group_totals
        group_totals[state] = group_totals.get(state, 0) + 1
    return {
        "records": list(records),
        "by_id": {record["id"]: record for record in records},
        "cells": cells,
        "totals": totals,
        "groups": sorted(cells),
    }


def serialize(index, meter=None):
    """Write a ledger out as deterministic bytes.

    The payload carries no wall clock: identical batches always encode to the
    same bytes, so rewriting a ledger cell-for-cell reproduces the payload.
    """
    meter = Meter() if meter is None else meter
    groups = index["groups"]
    subs = sorted({sub for gslot in index["cells"].values() for sub in gslot})
    tags = sorted(
        {
            tag
            for gslot in index["cells"].values()
            for sslot in gslot.values()
            for block in sslot.values()
            for tag in block
        }
    )
    rows = []
    for record in index["records"]:
        meter.charge(1)
        rows.append(
            [
                record["id"],
                groups.index(record["asset"]),
                subs.index(record["benchmark"]),
                tags.index(record["control"]),
                STATES.index(record["status"]),
                record["risk"],
            ]
        )
    payload = {
        "m": _MAGIC,
        "g": groups,
        "s": subs,
        "t": tags,
        "r": rows,
    }
    return json.dumps(payload, indent=1, sort_keys=True).encode("utf-8")


def deserialize(data):
    """Rebuild a ledger from :func:`serialize` output."""
    payload = json.loads(data.decode("utf-8"))
    if payload.get("m") != _MAGIC:
        raise ValueError("unknown ledger payload")
    groups = list(payload["g"])
    subs = list(payload["s"])
    tags = list(payload["t"])
    records = []
    for rid, g, s, t, st, w in payload["r"]:
        records.append(
            {
                "id": int(rid),
                "asset": groups[g],
                "benchmark": subs[s],
                "control": tags[t],
                "status": STATES[st],
                "risk": int(w),
            }
        )
    return build(records)
