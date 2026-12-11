"""Baseline compliance ledger.

Stages exchange plain dicts; the shapes below are the frozen contract.

    Record = {"id": int, "asset": str, "benchmark": str, "control": str,
              "status": str, "risk": int}
    Row    = {"benchmark": str, "findings": int, "worst": int,
              "permille": int}
    Spec   = {"asset": str, "status": str, "floor": int, "limit": int}

One line is a control a scanner graded on a node: the node, the benchmark the
control belongs to, the control number, whether it passed, failed or carried a
signed waiver, and a zero to one hundred risk figure for the finding.

Every stage bills abstract work units for what it touches.  A caller may hand
in a :class:`Meter`; without one the stage keeps a throw-away counter, so two
passes over one export bill the same.
"""

from __future__ import annotations

__all__ = ["Meter", "STATES", "__version__"]

__version__ = "1"

STATES = ("pass", "fail", "waiver")

STATE_AT = {name: position for position, name in enumerate(STATES)}


class Meter:
    """Counts abstract work units billed by the stages that touch a line."""

    __slots__ = ("units",)

    def __init__(self):
        self.units = 0

    def charge(self, amount=1):
        amount = int(amount)
        if amount > 0:
            self.units += amount

    def reset(self):
        self.units = 0

    def __repr__(self):  # pragma: no cover - debugging aid
        return "Meter(units=%d)" % self.units
