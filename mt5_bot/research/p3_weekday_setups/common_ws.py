# -*- coding: utf-8 -*-
"""Frozen hashes, cells and loader checks of the weekday run of the setup library (programme addendum 6 section 3ao part 3 /
addendum 8 section 3aq). The code of research/p3_setups is imported and not changed."""
from __future__ import annotations

import hashlib
from pathlib import Path
from types import SimpleNamespace

MT5 = Path(__file__).resolve().parents[2]
PROGRAMME = MT5 / "library" / "00_phase3_programme.md"
ADDENDUM6 = MT5 / "library" / "00_phase3_programme_addendum6.md"
ADDENDUM8 = MT5 / "library" / "00_phase3_programme_addendum8.md"
PROGRAMME_SHA = "38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca"
ADDENDUM6_SHA = "227cc47b7d1af4833bf00d6f1439f3aad28064f6fdb316d600d55a73178df9a2"
ADDENDUM8_SHA = "4a086d6b875c5e59b3df39a6c93f529beee550701883a04b4b1269704a8a5301"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
DATA_HASH = "8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0"
COST_MODEL = "cm-mt5-0.1"
TF = "H1"
CELLS = (("H1", "long", "index"), ("H1", "long", "fx_major_minor"), ("H1", "long", "fx_cross"))
EXPECTED_BASE_DEFS = {"long:index": 123, "long:fx_major_minor": 111, "long:fx_cross": 111}     # registry of P3-0028
S3_CELLS_CSV = MT5 / "research" / "p3_setups" / "tables" / "s3_cells.csv"           # cell order of P3-0028 (benchmark seed key)


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def frozen_hashes() -> dict:
    """Assert the three frozen files; returns the record for run.json."""
    out = {}
    for key, p, want in (("programme_sha256", PROGRAMME, PROGRAMME_SHA), ("addendum6_sha256", ADDENDUM6, ADDENDUM6_SHA),
                         ("addendum8_sha256", ADDENDUM8, ADDENDUM8_SHA)):
        got = sha(p)
        assert got == want, "%s is %s, not %s" % (p.name, got, want)
        out[key] = got
    return out


def install_loader_check():
    """Current loader rules (as research/p3_rerun/run_rr.py): the loader's rules string must equal v5 and every unit frame must carry
    broken_bar_rule D-046 and price_rule.rules_version == v5; otherwise the unit fails (and is listed). Patches H.load_unit in this
    process (forked workers inherit it)."""
    from research.p3_search import harness as H
    assert H.loader_rules_version() == LOADER_RULES, "loader rules string is %r" % H.loader_rules_version()
    if getattr(H.load_unit, "_ws_checked", False):
        return
    orig = H.load_unit

    def checked(*a, **k):
        df = orig(*a, **k)
        assert df.attrs.get("broken_bar_rule") == "D-046", "loader assertion: broken_bar_rule is %r" % (df.attrs.get("broken_bar_rule"),)
        pr = df.attrs.get("price_rule") or {}
        assert pr.get("rules_version") == LOADER_RULES, "loader assertion: price rules version is %r" % (pr.get("rules_version"),)
        return df

    checked._ws_checked = True
    H.load_unit = checked


def data_hash() -> str:
    from research.common import dataloader as dl
    from research.p3_atlas import common as C
    dh = dl.data_hash(C.REPO, C.EXPORT)
    assert dh == DATA_HASH, "data hash %s" % dh
    return dh


def build_cells(source: str = "real") -> list:
    """The three H1 cells with their base definitions exactly as run_stage3.build_cells makes them (stage-3 code, unchanged).
    source 'toy' (tests only): the toy cells of the stage-3 smoke mode."""
    from research.p3_setups import run_stage3 as R3
    from research.p3_setups.sim import adapter
    src = adapter.get(source)
    if source == "toy":
        cells = R3.build_cells(SimpleNamespace(smoke_toy=True, only=None), src, [TF])
    else:
        cells = R3.build_cells(SimpleNamespace(smoke_toy=False, only=set(CELLS)), src, [TF])
        got = {"%s:%s" % (c["track"], c["group"]): len(c["defs"]) for c in cells}
        assert got == EXPECTED_BASE_DEFS, "base definitions per cell %s" % got
    return cells


def cell_seed_ids(cells: list) -> dict:
    """Random-benchmark cell id = position of the cell in the cell table of P3-0028 (as run_stage3 --cell-order); toy: position."""
    import pandas as pd
    if S3_CELLS_CSV.exists() and cells and not cells[0]["group"].startswith("toy"):
        o = pd.read_csv(S3_CELLS_CSV, comment="#")
        m = {(r.tf, r.track, r.group): k for k, r in enumerate(o.itertuples(index=False))}
        return {(c["tf"], c["track"], c["group"]): m[(c["tf"], c["track"], c["group"])] for c in cells}
    return {(c["tf"], c["track"], c["group"]): k for k, c in enumerate(cells)}
