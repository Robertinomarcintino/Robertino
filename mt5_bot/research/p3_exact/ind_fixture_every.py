# -*- coding: utf-8 -*-
"""FIXTURE, not an indicator and not a strategy: events on fixed calendar bars, for engine tests only. Every ``every``-th bar (bar index from the first loaded bar, starting at ``start``) carries an event,
alternating long and short. The value at bar i depends on the index i only (no look-ahead, no market data used)."""
from __future__ import annotations

import numpy as np

META = {"name": "fixture_every", "author": "engine fixture", "source_file": None, "source_sha256": None, "pine_version": None, "defaults": {"every": 40, "start": 40},
        "outputs": {"long": {"kind": "event", "desc": "long event on every second marked bar"}, "short": {"kind": "event", "desc": "short event on the other marked bars"},
                    "state": {"kind": "side", "desc": "+1 after a long event until the next short event and the other way round (0 before the first)"}}}


def compute(bars: dict, every: int = 40, start: int = 40) -> dict:
    n = len(bars["t"])
    idx = np.arange(n)
    marked = (idx >= start) & ((idx - start) % every == 0)
    k = np.where(marked, (idx - start) // every, -1)
    lo = marked & (k % 2 == 0)
    sh = marked & (k % 2 == 1)
    state = np.zeros(n)
    cur = 0.0
    for i in range(n):
        if lo[i]:
            cur = 1.0
        elif sh[i]:
            cur = -1.0
        state[i] = cur
    return {"long": lo, "short": sh, "state": state}
