# -*- coding: utf-8 -*-
"""The 32 counted definitions of programme v1.33 s3y and their signal lists for the screening kernel (``research.p3_setups.sim.core``).

Definition = K (2, 3) x filter (none; event bar opens 07:00-17:59 UTC) x one of eight entries/targets:
 FADE-0 / FADE-1 x T50 / T100 and RETEST-50 / RETEST-100 x TH / 2R.
Stated for a run up (runs down are the mirror). Real prices: R = run high (run low for a run down), O = origin, Z = low of the run's first bar (high for a run down),
A = ATR(14) at the bar before the run.
 FADE-0 : market sell at the open of bar i + 1 (i = event bar). FADE-1: the first bar j in i+1 .. i+4 whose close is below the low of bar j-1; market sell at the open of j + 1.
          Stop R + 0.25 A. Target T50 = R - 0.5 (R - O), T100 = O. The kernel applies the 0.5 A floor from the fill, the 4 A skip, one position at a time.
 RETEST : buy limit at L50 = R - 0.5 (R - O) or L100 = O (top of the origin zone), valid for the 32 bars i+1 .. i+32, cancelled before the first bar that trades above R + 1 A
          (decision y3: a bar that touches the limit and exceeds R + 1 A in the same bar is NOT filled). Stop Z - 0.25 A. Target TH = R, or 2 R from the fill.
 Every trade is closed at the close of its 32nd bar at the latest (kernel convention: the entry bar is bar 1)."""
from __future__ import annotations

import numpy as np

from research.p3_setups.sim import core

KS = (2, 3)
FILTERS = ("none", "h07_17")
ENTRIES = ("FADE0-T50", "FADE0-T100", "FADE1-T50", "FADE1-T100", "RET50-TH", "RET50-2R", "RET100-TH", "RET100-2R")
STOP_A = 0.25
CONFIRM_BARS = 4
VALID_BARS = 32
CANCEL_A = 1.0
MAX_BARS = 32
EXIT_NATURAL = core.EXITS["EN"]
EXIT_2R = core.ExitSpec("R2_32", target_r=2.0, max_bars=MAX_BARS)
assert EXIT_NATURAL.max_bars == MAX_BARS


def definitions():
    return [(k, f, e) for k in KS for f in FILTERS for e in ENTRIES]


def def_name(d):
    return "K%d|%s|%s" % (d[0], "all" if d[1] == "none" else "07-17", d[2])


def exit_of(entry):
    return EXIT_2R if entry.endswith("2R") else EXIT_NATURAL


def rules_text(d):
    return "S3y impulse (programme v1.33) | %s | A=ATR(14) before the run | stop 0.25 A, floor 0.5 A, skip above 4 A | 32 bars | screening kernel with spread and commission, no financing" % def_name(d)


def build_signals(d, ev, o, h, l, c, hour, hold=None):
    """ev: concatenated event tables of ONE K (both sides) with keys i, i0, A, run_ext, origin, zone_end, side. Returns (sig dict for run_arrays, n_events_in_scope) or (None, n)."""
    k, filt, entry = d
    n = len(o)
    i = ev["i"]
    keep = np.ones(len(i), bool)
    if filt == "h07_17":
        keep &= (hour[i] >= 7) & (hour[i] <= 17)
    if not keep.any():
        return None, 0
    i, i0, A, R, O, Z, srun = (ev[x][keep] for x in ("i", "i0", "A", "run_ext", "origin", "zone_end", "side"))
    n_scope = int(len(i))
    if entry.startswith("FADE"):
        side = -srun
        stop = R + srun * STOP_A * A
        tgt = R - (0.5 if entry.endswith("T50") else 1.0) * (R - O)
        if entry.startswith("FADE0"):
            i_sig = i
            ok = np.ones(len(i), bool)
        else:
            i_sig = np.full(len(i), -1, np.int64)
            for q in range(len(i)):
                s = srun[q]
                for j in range(i[q] + 1, min(i[q] + CONFIRM_BARS, n - 1) + 1):
                    if (s > 0 and c[j] < l[j - 1]) or (s < 0 and c[j] > h[j - 1]):
                        i_sig[q] = j
                        break
            ok = i_sig >= 0
        m = len(i)
        sig = {"i_sig": i_sig, "side": side, "etype": np.zeros(m, np.int64), "entry_price": np.full(m, np.nan), "stop_price": stop, "expire_bars": np.full(m, np.nan),
               "cancel_level": np.full(m, np.nan), "cancel_side": np.zeros(m, np.int64), "natural_target": tgt, "A": A}
    else:
        side = srun
        lev = 0.5 if entry.startswith("RET50") else None
        L = (R - 0.5 * (R - O)) if lev else O.copy()
        stop = Z - srun * STOP_A * A
        exp = np.full(len(i), float(VALID_BARS))
        for q in range(len(i)):
            s = srun[q]
            thr = R[q] + s * CANCEL_A * A[q]
            last = min(i[q] + VALID_BARS, n - 1)
            for j in range(i[q] + 1, last + 1):
                if (s > 0 and h[j] > thr) or (s < 0 and l[j] < thr):
                    exp[q] = j - i[q] - 1
                    break
        tgt = R.copy() if entry.endswith("TH") else np.full(len(i), np.nan)
        m = len(i)
        sig = {"i_sig": i, "side": side, "etype": np.ones(m, np.int64), "entry_price": L, "stop_price": stop, "expire_bars": exp, "cancel_level": np.full(m, np.nan),
               "cancel_side": np.zeros(m, np.int64), "natural_target": tgt, "A": A}
        ok = np.ones(m, bool)
    sel = np.nonzero(ok)[0]
    if not len(sel):
        return None, n_scope
    order = sel[np.argsort(sig["i_sig"][sel], kind="stable")]
    out = {kk: np.ascontiguousarray(v[order]) for kk, v in sig.items()}
    return out, n_scope
