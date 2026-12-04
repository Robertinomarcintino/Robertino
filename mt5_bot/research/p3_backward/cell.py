# -*- coding: utf-8 -*-
"""Cells of s3aa: units, labels, features (with the cross-instrument ones), boundary, and the part-B guard.

Cells: the index cell of the harness (V.cell_rows, group 'index') and one commodity-and-metal cell per timeframe (instrument list written to a file before the
run: lists/cm_group_<TF>.txt, SHA-256 in the run record). One boundary per cell by the calendar rule on pooled bar times (H.cell_boundary; track mixed -> recent as
the other stages do)."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_backward import features as Fe
from research.p3_search import harness as H
from research.p3_search2 import conv as V

HERE = Path(__file__).resolve().parent
LISTS = HERE / "lists"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
PROGRAMME_SHA = "38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca"
PROGRAMME_FILE = HERE.parents[1] / "library" / "00_phase3_programme.md"
TFS = ("D1", "H1")
DROP_USDX_NOTE = "USDX and VIX are not dropped from the index cell: the cell is the harness cell"


def assert_programme() -> str:
    sha = hashlib.sha256(PROGRAMME_FILE.read_bytes()).hexdigest()
    assert sha == PROGRAMME_SHA, "programme file hash %s, expected %s" % (sha, PROGRAMME_SHA)
    return sha


def assert_loader() -> str:
    assert H.loader_rules_version() == LOADER_RULES, "loader rules are %r" % H.loader_rules_version()
    return LOADER_RULES


def list_sha(tf: str) -> str:
    return hashlib.sha256((LISTS / ("cm_group_%s.txt" % tf)).read_bytes()).hexdigest()


def build_lists() -> dict:
    """Instrument lists of the commodity-and-metal cells (every commodity and metal instrument of the harness universe, tracks long or recent, no duplicate contract,
    that has a history on the timeframe under the loader's rules and spread statistics). Only the loader and the cost tables are asked."""
    LISTS.mkdir(exist_ok=True)
    g = C.universe_table()
    c = g[(g["asset_class"] == "Commodities") & g["track"].isin(["long", "recent"]) & (g["group"] != "duplicate_contract")]
    st, _ = C.cost_tables()
    out = {}
    for tf in TFS:
        keep, left = [], []
        for r in c.itertuples(index=False):
            if r.symbol not in st.tables or not np.isfinite(st.overall.get(r.symbol, np.nan)):
                left.append((r.symbol, "no spread statistics"))
                continue
            try:
                b = H.load_unit(r.file_name, tf)
                assert len(b) >= 50
            except Exception as e:                                  # noqa: BLE001
                left.append((r.symbol, "%s: %s" % (type(e).__name__, e)))
                continue
            keep.append((r.symbol, r.file_name, r.track, r.sub_class))
        (LISTS / ("cm_group_%s.txt" % tf)).write_text("".join("%s\t%s\t%s\t%s\n" % k for k in keep))
        out[tf] = (keep, left)
    return out


def cell_defs(tf: str) -> list:
    """[{tf, track, group, rows, dropped}] : the harness index cells and the commodity_metal cell of the timeframe."""
    cells = [c for c in V.cell_rows(tf) if c["group"] == "index"]
    g = C.universe_table().set_index("symbol")
    rows = []
    for line in (LISTS / ("cm_group_%s.txt" % tf)).read_text().splitlines():
        sym, fn, track, sub = line.split("\t")
        rows.append({"symbol": sym, "file_name": fn, "group": "commodity", "track": "mixed", "sub_class": sub, "asset_class": g.loc[sym, "asset_class"]})
    cells.append({"tf": tf, "track": "mixed", "group": "commodity_metal", "rows": rows, "dropped": []})
    return cells


class PartBGuard:
    """Holds the part-B arrays. They can be taken once, and only after ``freeze()`` (model and thresholds fixed)."""

    def __init__(self, payload: dict):
        self._payload = payload
        self._frozen = False
        self._taken = False

    def freeze(self):
        self._frozen = True

    def take(self) -> dict:
        if not self._frozen:
            raise RuntimeError("part B is read only after the model is frozen")
        if self._taken:
            raise RuntimeError("part B has been read once already")
        self._taken = True
        p, self._payload = self._payload, None
        return p


def split_guard(arrs: dict, t: np.ndarray, bnd: int):
    """-> (part-A dict, guard holding the part-B dict)."""
    a = t < bnd
    return {k: v[a] for k, v in arrs.items()}, PartBGuard({k: v[~a] for k, v in arrs.items()})


def _usdx20(times: np.ndarray) -> np.ndarray:
    b = H.load_unit("USDX", "D1")
    c = b["close"].to_numpy(np.float64)
    r = c / np.r_[np.full(20, np.nan), c[:-20]] - 1.0
    left = pd.DataFrame({"t": np.asarray(times, np.int64)}).sort_values("t")
    right = pd.DataFrame({"t": b["time"].to_numpy(np.int64), "u": r})
    m = pd.merge_asof(left, right, on="t", direction="backward", tolerance=4 * 86400)
    out = pd.Series(m["u"].to_numpy(), index=left.index).reindex(np.arange(len(times)))
    return out.to_numpy()


def prep_cell(cdef: dict, limit: int = 0) -> dict:
    """Load all units of one cell; features, labels, boundary. Nothing from part B is used here except that the arrays exist (kept behind the guard in
    ``assemble``). Returns dict(cell info, units, errors)."""
    tf = cdef["tf"]
    st, _ = C.cost_tables()
    units, errors = [], list(cdef.get("dropped", []))
    for r in (cdef["rows"][:limit] if limit else cdef["rows"]):
        try:
            u = V.prep_unit(r, tf, st)
            assert u.frame.attrs.get("price_rule", {}).get("rules_version", "") == LOADER_RULES, "loader rules not v5 for %s" % r["symbol"]
            units.append(u)
        except Exception as e:                                      # noqa: BLE001 - recorded, instrument skipped (rule 7)
            errors.append({"tf": tf, "track": cdef["track"], "group": cdef["group"], "symbol": r["symbol"], "error": "%s: %s" % (type(e).__name__, str(e)[:120])})
    if len(units) < (1 if limit else C.MIN_GROUP):
        errors.append({"tf": tf, "track": cdef["track"], "group": cdef["group"], "symbol": "(cell)", "error": "cell dropped: %d instruments left" % len(units)})
        return {"cdef": cdef, "units": [], "errors": errors, "boundary": None}
    bnd, share, how = H.cell_boundary("recent" if cdef["track"] == "mixed" else cdef["track"], [u.t for u in units])
    return {"cdef": cdef, "units": units, "errors": errors, "boundary": int(bnd), "boundary_rule": how, "share_fixed": share}


def build_arrays(cell: dict) -> dict:
    """Features X (float32), labels, reach time, time, instrument index for the whole cell (A and B together, in instrument blocks), with the cross features.
    Row validity ``valid`` = all features finite and label known. Also per-instrument dicts needed by the trade simulation."""
    tf = cell["cdef"]["tf"]
    units = cell["units"]
    names = Fe.FEATURES[tf]
    uf = []
    for u in units:
        r = Fe.unit_features(u.frame, tf)
        lab, reach = Fe.make_labels(u.o, u.h, u.l, u.c, r["A"], Fe.H_BARS[tf])
        uf.append((r, lab, reach))
    # other5: mean over the other instruments of the cell of their 5-bar return in A, same bar time
    ser = [pd.Series(r["ret5"], index=u.t) for (r, _, _), u in zip(uf, units)]
    df = pd.concat(ser, axis=1)
    tot = df.sum(axis=1, skipna=True)
    cnt = df.notna().sum(axis=1)
    X, LAB, RT, T, INST, VALID = [], [], [], [], [], []
    dropped = {}
    for ii, ((r, lab, reach), u) in enumerate(zip(uf, units)):
        f = r["f"]
        own = r["ret5"]
        s_ = tot.reindex(u.t).to_numpy()
        k_ = cnt.reindex(u.t).to_numpy()
        own0 = np.where(np.isfinite(own), own, 0.0)
        ok_own = np.isfinite(own).astype(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            f["other5"] = np.where(k_ - ok_own >= 1, (s_ - own0) / (k_ - ok_own), np.nan)
        if tf == "D1":
            f["usdx20"] = _usdx20(u.t)
        M = np.column_stack([f[n] for n in names]).astype(np.float32)
        ok_row = np.isfinite(M).all(axis=1) & (lab >= 0)
        dropped[u.symbol] = {"bars": int(len(u.t)), "valid": int(ok_row.sum())}
        X.append(M)
        LAB.append(lab)
        RT.append(np.where(reach >= 0, u.t[np.clip(reach, 0, len(u.t) - 1)], -1))
        T.append(u.t)
        INST.append(np.full(len(u.t), ii, np.int16))
        VALID.append(ok_row)
    return {"names": names, "X": np.concatenate(X), "lab": np.concatenate(LAB), "reach_t": np.concatenate(RT), "t": np.concatenate(T),
            "inst": np.concatenate(INST), "valid": np.concatenate(VALID), "rows_per_inst": dropped,
            "A": [r["A"] for r, _, _ in uf], "lab_by_inst": [l_ for _, l_, _ in uf], "feat_by_inst_offsets": np.cumsum([0] + [len(u.t) for u in units])}
