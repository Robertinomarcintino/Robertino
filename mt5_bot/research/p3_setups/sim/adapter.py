# -*- coding: utf-8 -*-
"""Signal source: the real signal library (imported lazily) or the toy generator. Both expose SETUPS, applicable(setup, tf,
group) and build(bars, tf, setup) -> DataFrame with the fixed interface columns."""
from __future__ import annotations

import importlib


class SignalSourceMissing(ImportError):
    pass


def real():
    try:
        return importlib.import_module("research.p3_setups.signals")
    except ImportError as e:         # the module may not exist yet (built in parallel)
        raise SignalSourceMissing("research.p3_setups.signals is not available: %s" % e) from e


def toy():
    from . import toy as _toy
    return _toy


def get(name: str):
    if name == "real":
        return real()
    if name == "toy":
        return toy()
    raise ValueError("signal source must be 'real' or 'toy'")


def real_available() -> bool:
    try:
        m = real()
        return all(hasattr(m, k) for k in ("build", "SETUPS", "applicable"))
    except SignalSourceMissing:
        return False
