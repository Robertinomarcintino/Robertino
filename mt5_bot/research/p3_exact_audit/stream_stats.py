# -*- coding: utf-8 -*-
"""Bounded-memory statistics over the per-trade file of a run (100 to 400 million trades), shared by `describe_against_luck.py` and `result_page.py`.
Nothing here holds a column of the file in memory: the file is read in chunks and reduced to counts and sums per group; the values that an exact MEDIAN needs are written once to a spill file on disk
(8 bytes value + 4 bytes group per trade) and the median of each group is then found EXACTLY by a bounded-memory selection (`exact_group_medians`), never by an approximate quantile.
Exact median method: every value is mapped to an order-preserving unsigned 64-bit key (the float bits, sign handled). For each wanted rank (the middle one, or the two middle ones of an even group) a range of keys
[lo, hi] is kept that is known to hold the rank. A pass over the spill counts the values of each group per bin of the range (2**k equal bins); the bin holding the rank becomes the new range. When the number of
values left in the range fits the memory budget, a pass collects exactly those values and the rank is taken from them (np.partition); when the range is a single key the value is that key. Ties and a rank at a bin
edge need no special case: the counts decide the bin. The result is the same value pandas' median gives (for an even group the mean of the two middle values)."""
import os
import shutil
import tempfile

import numpy as np
import pandas as pd

_MSB = np.uint64(1 << 63)
_ALL = (1 << 64) - 1


def sortable_keys(v: np.ndarray) -> np.ndarray:
    """Order-preserving unsigned 64-bit keys of float64 values (no NaN). A negative zero counts as the zero."""
    u = np.ascontiguousarray(v + 0.0).view(np.uint64)
    return np.where((u >> np.uint64(63)) == 1, ~u, u | _MSB)


def key_to_float(k: int) -> float:
    k = int(k)
    u = (k & ~(1 << 63)) if k >> 63 else (~k & _ALL)
    return float(np.array([u], dtype=np.uint64).view(np.float64)[0])


class Spill:
    """Values (float64) and group ids (int32) appended to two files in a directory and read back in chunks, in the order written."""

    def __init__(self, dirpath, name):
        self.vpath, self.gpath = os.path.join(dirpath, name + ".f8"), os.path.join(dirpath, name + ".i4")
        self._v, self._g, self.n = open(self.vpath, "wb"), open(self.gpath, "wb"), 0

    def append(self, vals: np.ndarray, gids: np.ndarray):
        np.ascontiguousarray(vals, dtype=np.float64).tofile(self._v)
        np.ascontiguousarray(gids, dtype=np.int32).tofile(self._g)
        self.n += len(vals)

    def close(self):
        for f in (self._v, self._g):
            if not f.closed:
                f.close()

    def chunks(self, size: int = 4_000_000):
        self.close()
        with open(self.vpath, "rb") as fv, open(self.gpath, "rb") as fg:
            while True:
                v = np.fromfile(fv, dtype=np.float64, count=size)
                if not len(v):
                    return
                yield v, np.fromfile(fg, dtype=np.int32, count=len(v))

    def remove(self):
        self.close()
        for p in (self.vpath, self.gpath):
            if os.path.exists(p):
                os.remove(p)


def make_spill_dir(base=None) -> str:
    """A fresh temporary directory for the spill files (under `base`, or $CZ_SPILL_DIR, or the system temp directory)."""
    return tempfile.mkdtemp(prefix="cz_spill_", dir=base or os.environ.get("CZ_SPILL_DIR") or None)


def remove_spill_dir(path):
    shutil.rmtree(path, ignore_errors=True)


def exact_group_medians(chunks_fn, n_groups: int, budget: int = 12_000_000, hist_cells: int = 6_000_000) -> np.ndarray:
    """Exact median of the values of each group. `chunks_fn()` gives an iterator of (values float64 without NaN, group ids); ids outside [0, n_groups) are ignored; it is called several times (one pass each).
    `budget`: the most values collected in memory at once. `hist_cells`: the most counters of one histogram (groups x bins). Returns float64, NaN for an empty group."""
    G = int(n_groups)
    out = np.full(G, np.nan)
    if G == 0:
        return out
    counts = np.zeros(G, dtype=np.int64)
    for v, g in chunks_fn():
        m = (g >= 0) & (g < G)
        if m.any():
            counts += np.bincount(g[m], minlength=G)
    kb = 12
    while G * (1 << kb) > hist_cells and kb > 2:
        kb -= 1
    NB = 1 << kb
    n_nonempty = counts > 0
    k_lo = np.where(n_nonempty, (counts - 1) // 2, 0)
    k_hi = np.where(n_nonempty, counts // 2, 0)
    # one set of rank tasks for the lower middle rank, one for the upper middle rank (only for groups where the two differ)
    sets = []
    for rank, active in ((k_lo, n_nonempty), (k_hi, n_nonempty & (k_hi != k_lo))):
        sets.append({"rank": rank.astype(np.int64), "pending": active.copy(), "lo": np.zeros(G, dtype=np.uint64), "hi": np.full(G, _ALL, dtype=np.uint64),
                     "below": np.zeros(G, dtype=np.int64), "cnt": counts.copy(), "res": np.full(G, np.nan)})
    while any(s["pending"].any() for s in sets):
        # a range of one key: its value is known
        for s in sets:
            one = s["pending"] & (s["lo"] == s["hi"])
            for gi in np.flatnonzero(one):
                s["res"][gi] = key_to_float(s["lo"][gi])
            s["pending"] &= ~one
        cand = [(int(s["cnt"][gi]), si, int(gi)) for si, s in enumerate(sets) for gi in np.flatnonzero(s["pending"])]
        if not cand:
            break
        cand.sort()
        taken, used = [], 0
        for c, si, gi in cand:
            if used + c > budget:
                break
            taken.append((si, gi))
            used += c
        for s in sets:
            s["collect"] = np.zeros(G, dtype=bool)
            s["hist"] = s["pending"].copy()
            s["shift"] = np.zeros(G, dtype=np.uint64)
        for si, gi in taken:
            sets[si]["collect"][gi] = True
            sets[si]["hist"][gi] = False
        for s in sets:
            for gi in np.flatnonzero(s["hist"]):
                s["shift"][gi] = max(0, (int(s["hi"][gi]) - int(s["lo"][gi])).bit_length() - kb)
            s["hist_counts"] = np.zeros(G * NB, dtype=np.int64) if s["hist"].any() else None
            s["got_g"], s["got_v"] = [], []
        for v, g in chunks_fn():
            m = (g >= 0) & (g < G)
            if not m.all():
                v, g = v[m], g[m]
            if not len(v):
                continue
            keys = sortable_keys(v)
            gi64 = g.astype(np.int64)
            for s in sets:
                inr = None
                for kind in ("collect", "hist"):
                    flag = s[kind]
                    if not flag.any():
                        continue
                    sel = flag[g]
                    if not sel.any():
                        continue
                    idx = np.flatnonzero(sel)
                    gg, kk = gi64[idx], keys[idx]
                    ok = (kk >= s["lo"][gg]) & (kk <= s["hi"][gg])
                    idx, gg, kk = idx[ok], gg[ok], kk[ok]
                    if kind == "collect":
                        s["got_g"].append(gg)
                        s["got_v"].append(v[idx])
                    else:
                        b = (kk - s["lo"][gg]) >> s["shift"][gg]
                        s["hist_counts"] += np.bincount(gg * NB + b.astype(np.int64), minlength=G * NB)
        for s in sets:
            if s["got_g"]:
                gg, vv = np.concatenate(s["got_g"]), np.concatenate(s["got_v"])
                order = np.argsort(gg, kind="stable")
                gg, vv = gg[order], vv[order]
                bounds = np.flatnonzero(np.diff(gg)) + 1
                starts = np.concatenate([[0], bounds])
                ends = np.concatenate([bounds, [len(gg)]])
                for a, b in zip(starts, ends):
                    gi = int(gg[a])
                    k = int(s["rank"][gi] - s["below"][gi])
                    if b - a != s["cnt"][gi]:
                        raise RuntimeError("exact median: collected %d values for a group that should hold %d" % (b - a, s["cnt"][gi]))
                    s["res"][gi] = float(np.partition(vv[a:b], k)[k])
                    s["pending"][gi] = False
                s["got_g"], s["got_v"] = [], []
            if s["hist_counts"] is not None:
                gs = np.flatnonzero(s["hist"])
                H = s["hist_counts"].reshape(G, NB)[gs]
                cum = np.cumsum(H, axis=1)
                if not np.array_equal(cum[:, -1], s["cnt"][gs]):
                    raise RuntimeError("exact median: the histogram does not hold the counted values")
                t = s["rank"][gs] - s["below"][gs]
                b = (cum > t[:, None]).argmax(axis=1)
                ar = np.arange(len(gs))
                s["below"][gs] += cum[ar, b] - H[ar, b]
                s["cnt"][gs] = H[ar, b]
                sh = s["shift"][gs]
                lo2 = s["lo"][gs] + (b.astype(np.uint64) << sh)
                room = s["hi"][gs] - lo2
                width = (np.uint64(1) << sh) - np.uint64(1)
                s["hi"][gs] = lo2 + np.minimum(width, room)
                s["lo"][gs] = lo2
                s["hist_counts"] = None
    res = sets[0]["res"].copy()
    both = sets[1]["res"]
    differ = n_nonempty & (k_hi != k_lo)
    res[differ] = (sets[0]["res"][differ] + both[differ]) / 2
    res[~n_nonempty] = np.nan
    return res


def read_chunks(path, usecols, chunk: int = 2_000_000):
    """The per-trade file in chunks, exactly as the scripts have always read it (`comment="#"`, only the columns asked for)."""
    return pd.read_csv(path, comment="#", usecols=list(usecols), chunksize=chunk)


def _merge_sums(parts, cols):
    d = pd.concat(parts)
    return d.groupby(level=list(range(d.index.nlevels)))[cols].sum()


def means_by_keys(path, inst_of_unit, chunk: int = 2_000_000):
    """For the result page: the number of rows of the whole file, and sum and count of `r_after_commission` per (instrument, zone, side) with the instrument given by `inst_of_unit(unit id)` (None: no instrument).
    Returns (n_rows, frame with columns instrument (None for a unit without one), zone, side, r_sum, r_n)."""
    n_total, parts, acc = 0, [], None
    inst_ids, inst_names, unit_inst = {}, [], {}
    for ch in read_chunks(path, ["unit_id", "zone", "side", "r_after_commission"], chunk):
        n_total += len(ch)
        codes, uniq = pd.factorize(ch["unit_id"])
        ids = np.empty(len(uniq) + 1, dtype=np.int64)
        for j, name in enumerate(uniq):
            if name not in unit_inst:
                nm = inst_of_unit(name)
                if nm is None:
                    unit_inst[name] = -1
                else:
                    if nm not in inst_ids:
                        inst_ids[nm] = len(inst_names)
                        inst_names.append(nm)
                    unit_inst[name] = inst_ids[nm]
            ids[j] = unit_inst[name]
        ids[len(uniq)] = -1                                 # code -1 (missing unit id) indexes the last entry
        d = pd.DataFrame({"i": ids[codes], "zone": ch["zone"].to_numpy(), "side": ch["side"].to_numpy(), "r": ch["r_after_commission"].to_numpy(dtype=np.float64)})
        g = d.groupby(["i", "zone", "side"])["r"]
        parts.append(pd.DataFrame({"r_sum": g.sum(), "r_n": g.count()}))
        if len(parts) >= 8:
            acc = _merge_sums(([acc] if acc is not None else []) + parts, ["r_sum", "r_n"])
            parts = []
    if parts:
        acc = _merge_sums(([acc] if acc is not None else []) + parts, ["r_sum", "r_n"])
    if acc is None:
        return n_total, pd.DataFrame({"instrument": [], "zone": [], "side": [], "r_sum": [], "r_n": []})
    acc = acc.reset_index()
    acc["instrument"] = [inst_names[i] if i >= 0 else None for i in acc["i"]]
    return n_total, acc[["instrument", "zone", "side", "r_sum", "r_n"]]
