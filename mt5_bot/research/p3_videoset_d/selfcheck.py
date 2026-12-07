# -*- coding: utf-8 -*-
"""On-chart self-check of the rebuilt indicators (lead's design D-136; engineering only, no strategy test, no result).

The platform's own candles of one chart are held (`tv_candles`). Our rebuild runs on them; for every output key we compute CHECK SUMS in blocks of bars. A copy of the indicator's
script gets lines appended at its end (source above unchanged) that compute the same check sums on the chart, compare them with ours (constants in the lines) and show a small table.

    python -m research.p3_videoset_d.selfcheck build [--only a,b] [--symbol PEPPERSTONE:EURUSD] [--tf 1D] [--mintick 0.00001]
    python -m research.p3_videoset_d.selfcheck explain <name> [--symbol ..] [--tf ..]
    python -m research.p3_videoset_d.selfcheck custom probe_x<name> key1,key2,.. [--symbol ..] [--tf ..]   # one compact script from chosen probe keys (small targeted run on the connection)
    python -m research.p3_videoset_d.selfcheck read <name> <values.json> [--symbol ..] [--tf ..]     # plot values returned for a probe script -> per key identical / differs in blocks fb..lb

CHECK-SUM DEFINITION (both sides implement it identically)
  * bars: every bar with opening time t_ms < seal_cut.SEALED_START_MS; i = bar index from 0 (first bar of the chart); N = number of such bars; T0 = time of bar 0 in ms.
  * block length L = 256, block of bar i is b = i // L, B = ceil(N / L); weight w(i) = (i % 89) + 1.
  * keys 0..4 are the candles open, high, low, close, volume (names __o __h __l __c __v); keys 5.. are the exposed output keys of the indicator (or the probe expressions).
  * per key a scale s (float): all non-empty values integers -> 1; else m = max|v|, e = ceil(log10 m), s = 10 ** (8 - e) limited to 1 .. 1e8; no value or m == 0 -> 1.
    TIE RULE (added 2026-12-07 after a platform run): a value whose scaled form lies within TIE_EPS of a rounding boundary (x.5) can round either way from floating-point noise in the 16th
    digit, although both sides hold the same number (seen on the platform: a 20-bar smoothed average of 4-decimal prices, exactly halfway at the 8th digit). When our own series has such a
    value and s >= 10, the scale becomes s * m / 10 with the first m of TIE_STEPS for which no value lies that close (if none, the m with the widest margin). The scale is still a constant
    of the key written into the lines, so both sides stay identical in arithmetic.
  * per bar and key: h = 987654321.0 * w if the value is empty (NaN), else floor(v * s + 0.5) * w.
  * acc[k][b] = sum of h over the bars of block b, added bar by bar in ascending order as float64 (plain sequential +=).
Output: ONLY the private folder (`<private>/selfcheck/`), same out-dir guard as manual_copy (never inside the repository). Third-party source text is never written inside the repository; this
module contains none. Sources without a version line, ict_turtle and ict_unicorn (and any source that limits its own calculation with `calc_bars_count`) are refused with a clear message.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

from . import compare_export as CE
from . import gen_probes
from . import harness as H
from . import manual_copy as MC
from . import pine_ta as T
from . import probe_spec as PS
from . import tv_candles
from .seal_cut import SEALED_START_MS

SELFCHECK_DIR = H.PRIVATE_DIR / "selfcheck"
L = 256
WMOD = 89
EMPTY_H = 987654321.0
CANDLE_NAMES = ["__o", "__h", "__l", "__c", "__v"]
CANDLE_EXPR = ["open", "high", "low", "close", "volume"]
CANDLE_KEYS = ["o", "h", "l", "c", "v"]
MAX_LINE = 900
CHUNK_LINE = 820                 # an array.from line is cut before it gets longer than this
MAX_ABS_SCALED = 1e11            # keeps every block sum below 2**53 (sums stay exact, order cannot matter)
TIE_EPS = 1e-5                   # scaled units: closer than this to a rounding boundary counts as a tie (float noise of two equal calculations stays far below it)
TIE_STEPS = (10, 7, 9, 6, 8, 3)  # tenths of the power-of-ten scale, tried in this order (10 = the plain power of ten)
DEFAULT_SYMBOL = "PEPPERSTONE:EURUSD"
DEFAULT_TF = "1D"
DEFAULT_MINTICK = 0.00001        # EURUSD on that feed (given by the lead)
DEFERRED = {
    "ict_turtle": "its output depends on the number of bars on the chart at the moment of the check (lead decides how to handle that)",
    "ict_unicorn": "its output depends on the number of bars on the chart at the moment of the check (lead decides how to handle that)",
}


class Unsupported(ValueError):
    """A source the self-check does not handle in this pass (message says why)."""


# ====================================================================================================================================================== check sums (Python side)
def block_count(n: int) -> int:
    return -(-int(n) // L)


def tie_margin(values, scale: float) -> float:
    """Smallest distance of a scaled non-empty value to a rounding boundary of floor(v * s + 0.5) (0.5 = as far as possible, 0 = exactly on the boundary). No value -> 0.5."""
    v = np.asarray(values, dtype=np.float64)
    f = v[~np.isnan(v)]
    if len(f) == 0:
        return 0.5
    y = f * scale
    return float(np.min(np.abs((y - np.floor(y)) - 0.5)))


def choose_scale(values) -> float:
    """Scale of one key from OUR series (see module text). Raises ValueError for an infinite value or a magnitude the check cannot hold exactly."""
    v = np.asarray(values, dtype=np.float64)
    if np.isinf(v).any():
        raise ValueError("infinite value")
    f = v[~np.isnan(v)]
    if len(f) == 0:
        return 1.0
    if bool(np.all(f == np.floor(f))):
        s = 1.0
    else:
        m = float(np.max(np.abs(f)))
        if m == 0.0:
            s = 1.0
        else:
            e = math.ceil(math.log10(m))
            p = 8 - e
            s = float(10 ** min(max(p, 0), 8))
            if s >= 10.0:
                best, best_gap = s, -1.0
                for step in TIE_STEPS:
                    cand = s / 10.0 * step                  # exact: s is a power of ten >= 10
                    gap = tie_margin(f, cand)
                    if gap > best_gap:
                        best, best_gap = cand, gap
                    if gap >= TIE_EPS:
                        best = cand
                        break
                s = best
    if float(np.max(np.abs(f))) * s >= MAX_ABS_SCALED:
        raise ValueError("magnitude too large for an exact check sum (|value * scale| >= %g)" % MAX_ABS_SCALED)
    return s


def bar_terms(values, scale: float) -> np.ndarray:
    """h per bar: EMPTY_H * w for an empty value, else floor(v * s + 0.5) * w (float64, same operations as the platform lines)."""
    v = np.asarray(values, dtype=np.float64)
    w = (np.arange(len(v)) % WMOD + 1).astype(np.float64)
    with np.errstate(invalid="ignore"):
        h = np.floor(v * scale + 0.5) * w
    return np.where(np.isnan(v), EMPTY_H * w, h)


def check_sums(series, scales) -> np.ndarray:
    """acc[k][b]: sequential float64 sums of h over each block (bar by bar, ascending; no np.sum). series: list of K arrays of the same length N."""
    K = len(series)
    n = len(series[0]) if K else 0
    B = block_count(n)
    acc = np.zeros((K, B), dtype=np.float64)
    for k in range(K):
        if len(series[k]) != n:
            raise ValueError("series %d has length %d, expected %d" % (k, len(series[k]), n))
        h = bar_terms(series[k], scales[k]).tolist()
        for b in range(B):
            s = 0.0
            for x in h[b * L:(b + 1) * L]:
                s += x
            acc[k, b] = s
    return acc


def compare_acc(acc_platform, acc_expected) -> list:
    """What the on-chart table shows: for every key whose sums differ (difference platform - expected, `!= 0`, NaN counts as different): (key index, first differing block, that difference)."""
    a = np.asarray(acc_platform, dtype=np.float64)
    e = np.asarray(acc_expected, dtype=np.float64)
    if a.shape != e.shape:
        raise ValueError("shape %s vs %s" % (a.shape, e.shape))
    out = []
    for k in range(a.shape[0]):
        with np.errstate(invalid="ignore"):
            d = a[k] - e[k]
        bad = np.nonzero(d != 0)[0]
        if len(bad):
            out.append((k, int(bad[0]), float(d[bad[0]])))
    return out


def table_summary(diffs: list, names: list, n_candle_keys: int = 5) -> dict:
    """Counts and listing as the table's three lines would read them (candle keys counted apart; at most 14 listed)."""
    cbad = sum(1 for k, _, _ in diffs if k < n_candle_keys)
    bad = len(diffs) - cbad
    return {"candle_bad": cbad, "value_bad": bad, "all_identical": bad == 0, "candles_ok": cbad == 0,
            "listed": [(names[k], b, d) for k, b, d in diffs][:14]}


def tf_minutes_of(tf: str) -> float:
    m = re.fullmatch(r"(\d*)\s*([mMhHdDwW]?)", tf.strip())
    if not m or not (m.group(1) or m.group(2)):
        raise ValueError("bar size %r not understood" % tf)
    k = int(m.group(1) or 1)
    u = m.group(2)
    mult = {"": 1, "m": 1, "M": 1, "h": 60, "H": 60, "d": 1440, "D": 1440, "w": 10080, "W": 10080}[u]
    return float(k * mult)


# ====================================================================================================================================================== Pine text
def fmt_num(x: float) -> str:
    """repr of the float64; never an exponent form (digits written out in full)."""
    x = float(x)
    if not math.isfinite(x):
        raise ValueError("non-finite number in the expectation table")
    r = repr(x)
    if "e" in r or "E" in r:
        from decimal import Decimal
        r = format(Decimal(x), "f")
        if "." not in r:
            r += ".0"
    return r


def _chunks(prefix: str, items: list, suffix: str, per_line: int | None = None) -> list:
    """Lines `prefix + ", ".join(chunk) + suffix`, each at most CHUNK_LINE characters (and at most per_line items)."""
    out, cur = [], []
    for it in items:
        cand = cur + [it]
        too_long = len(prefix) + len(", ".join(cand)) + len(suffix) > CHUNK_LINE
        if cur and (too_long or (per_line is not None and len(cand) > per_line)):
            out.append(prefix + ", ".join(cur) + suffix)
            cur = [it]
        else:
            cur = cand
    if cur:
        out.append(prefix + ", ".join(cur) + suffix)
    return out


def render_block(version: int, label: str, names: list, exprs: list, scales: list, acc, n: int, t0_ms: int, probe: bool = False) -> dict:
    """The appended lines (list of text lines, no line ends). `names` has K entries (the five candle names first), `exprs` the K-5 key expressions (Pine text, global scope).
    Returns {"lines", "build_id", "K", "B", "n_added"}; build id = first 8 hex of the SHA-256 of the lines (joined by \\n) WITHOUT the table title line."""
    K, B = len(names), block_count(n)
    acc = np.asarray(acc, dtype=np.float64)
    if version not in (4, 5, 6):
        raise Unsupported("Pine version %s is not handled" % version)
    if acc.shape != (K, B) or len(scales) != K or len(exprs) != K - 5 or list(names[:5]) != CANDLE_NAMES:
        raise ValueError("inconsistent block inputs: acc %s, scales %d, exprs %d, names %d" % (acc.shape, len(scales), len(exprs), K))
    if '"' in label or "\\" in label:
        raise ValueError("label must not contain quotes")
    if probe and B > 100:
        raise ValueError("a probe code is first block * 100 + last block: more than 100 blocks (%d) cannot be coded" % B)
    v4 = version == 4
    TS = "tostring" if v4 else "str.tostring"
    FL = "floor" if v4 else "math.floor"
    exp_all = [fmt_num(x) for x in acc.reshape(-1)]
    scale_txt = [fmt_num(s) for s in scales]
    name_txt = ['"%s"' % nm for nm in names]
    A = []
    A.append("// ===== self-check, added lines (everything above is unchanged) =====")
    A.append("var int zzsc_L = %d" % L)
    A.append("var int zzsc_B = %d" % B)
    A.append("var int zzsc_K = %d" % K)
    if v4:
        A.append("var zzsc_acc = array.new_float(%d, 0.0)" % (K * B))
        A.append("var zzsc_exp = array.new_float(0)")
        A.append("var zzsc_scale = array.new_float(0)")
        A.append("var zzsc_name = array.new_string(0)")
        A.append("var zzsc_blk_t = array.new_int(%d, 0)" % B)
    else:
        A.append("var float[] zzsc_acc = array.new_float(%d, 0.0)" % (K * B))
        A.append("var float[] zzsc_exp = array.new_float(0)")
        A.append("var float[] zzsc_scale = array.new_float(0)")
        A.append("var string[] zzsc_name = array.new_string(0)")
        A.append("var int[] zzsc_blk_t = array.new_int(%d, 0)" % B)
    A.append("var int zzsc_n = 0")
    A.append("var int zzsc_t0 = 0")
    A.append("if barstate.isfirst")
    if v4:
        for x in exp_all:
            A.append("    array.push(zzsc_exp, %s)" % x)
        for x in scale_txt:
            A.append("    array.push(zzsc_scale, %s)" % x)
        for x in name_txt:
            A.append("    array.push(zzsc_name, %s)" % x)
    else:
        for k in range(K):
            A.extend(_chunks("    array.concat(zzsc_exp, array.from(", exp_all[k * B:(k + 1) * B], "))"))
        A.extend(_chunks("    array.concat(zzsc_scale, array.from(", scale_txt, "))", 20))
        A.extend(_chunks("    array.concat(zzsc_name, array.from(", name_txt, "))", 10))
    for k in range(K):
        A.append("float zzsc_v%d = %s" % (k, CANDLE_EXPR[k] if k < 5 else exprs[k - 5]))
    A.append("bool zzsc_in = time < %d" % SEALED_START_MS)
    A.append("zzsc_add(zzsc_pk, zzsc_pv, zzsc_pu) =>" if v4 else "zzsc_add(int zzsc_pk, float zzsc_pv, bool zzsc_pu) =>")
    A.append("    int zzsc_blk = int(bar_index / zzsc_L)")
    A.append("    if zzsc_pu and zzsc_blk < zzsc_B")
    A.append("        int zzsc_i = zzsc_pk * zzsc_B + zzsc_blk")
    A.append("        float zzsc_w = (bar_index %% %d) + 1" % WMOD)
    A.append("        float zzsc_h = na(zzsc_pv) ? %s * zzsc_w : %s(zzsc_pv * array.get(zzsc_scale, zzsc_pk) + 0.5) * zzsc_w" % (fmt_num(EMPTY_H), FL))
    A.append("        array.set(zzsc_acc, zzsc_i, array.get(zzsc_acc, zzsc_i) + zzsc_h)")
    A.append("    true")
    A.append("if zzsc_in")
    A.append("    if zzsc_n == 0")
    A.append("        zzsc_t0 := time")
    A.append("    zzsc_n := zzsc_n + 1")
    A.append("    if bar_index % zzsc_L == 0 and int(bar_index / zzsc_L) < zzsc_B")
    A.append("        array.set(zzsc_blk_t, int(bar_index / zzsc_L), time)")
    for k in range(K):
        A.append("zzsc_add(%d, zzsc_v%d, zzsc_in)" % (k, k))
    if probe:
        A.append("var int zzsc_different = -1")
        A.append("var int zzsc_checked = 0")
        A.append("var int[] zzsc_fb = array.new_int(%d, -1)" % K)
    A.append("var table zzsc_tab = table.new(position.middle_center, 1, 4, bgcolor = color.white, frame_color = color.black, frame_width = 2, border_width = 1)")
    A.append("if barstate.islast or barstate.islastconfirmedhistory")
    A.append("    int zzsc_bad = 0")
    A.append("    int zzsc_cbad = 0")
    A.append('    string zzsc_list = ""')
    A.append("    for zzsc_kk = 0 to zzsc_K - 1")
    A.append("        int zzsc_fb1 = -1")
    A.append("        int zzsc_lb1 = -1")
    A.append("        int zzsc_nb1 = 0")
    A.append("        float zzsc_fd1 = 0.0")
    A.append("        for zzsc_bb = 0 to zzsc_B - 1")
    A.append("            float zzsc_dd = array.get(zzsc_acc, zzsc_kk * zzsc_B + zzsc_bb) - array.get(zzsc_exp, zzsc_kk * zzsc_B + zzsc_bb)")
    A.append("            if zzsc_dd != 0")
    A.append("                if zzsc_fb1 < 0")
    A.append("                    zzsc_fb1 := zzsc_bb")
    A.append("                    zzsc_fd1 := zzsc_dd")
    A.append("                zzsc_lb1 := zzsc_bb")
    A.append("                zzsc_nb1 := zzsc_nb1 + 1")
    if probe:
        A.append("        array.set(zzsc_fb, zzsc_kk, zzsc_fb1 >= 0 ? zzsc_fb1 * 100 + zzsc_lb1 : -1)")
    A.append("        if zzsc_fb1 >= 0")
    A.append("            if zzsc_kk < 5")
    A.append("                zzsc_cbad := zzsc_cbad + 1")
    A.append("            else")
    A.append("                zzsc_bad := zzsc_bad + 1")
    A.append("            if zzsc_bad + zzsc_cbad <= 24")
    A.append("                int zzsc_bt = array.get(zzsc_blk_t, zzsc_fb1)")
    A.append("                int zzsc_bl = array.get(zzsc_blk_t, zzsc_lb1)")
    A.append('                zzsc_list := zzsc_list + array.get(zzsc_name, zzsc_kk) + "  |  " + %s(year(zzsc_bt)) + "-" + %s(month(zzsc_bt)) + " .. " + %s(year(zzsc_bl)) + "-" + %s(month(zzsc_bl)) + "  |  " + %s(zzsc_nb1) + " of %d blocks  |  " + %s(zzsc_fd1) + "\\n"' % (TS, TS, TS, TS, TS, B, TS))
    A.append("    bool zzsc_cok = zzsc_cbad == 0 and zzsc_n == %d and zzsc_t0 == %d" % (n, t0_ms))
    A.append('    string zzsc_l1 = zzsc_cok ? "Candles: the prepared ones (" + %s(zzsc_n) + " checked, " + %s(bar_index + 1) + " on chart)" : "CANDLES DIFFER from the prepared ones (" + %s(zzsc_n) + " checked, expected %d)"' % (TS, TS, TS, n))
    A.append('    string zzsc_l2 = zzsc_bad == 0 ? "ALL %d VALUES IDENTICAL" : %s(zzsc_bad) + " of %d VALUES DIFFERENT"' % (K - 5, TS, K - 5))
    if probe:
        A.append("    zzsc_different := zzsc_bad + zzsc_cbad")
        A.append("    zzsc_checked := zzsc_n")
    title_at = len(A)                                    # the title line goes here, it is not part of the build id
    A.append("    table.cell(zzsc_tab, 0, 1, zzsc_l1, text_color = zzsc_cok ? color.green : color.red, text_size = size.large)")
    A.append("    table.cell(zzsc_tab, 0, 2, zzsc_l2, text_color = zzsc_bad == 0 ? color.green : color.red, text_size = size.large)")
    A.append("    table.cell(zzsc_tab, 0, 3, zzsc_list, text_color = color.black, text_size = size.normal, text_halign = text.align_left)")
    build_id = hashlib.sha256("\n".join(A).encode("utf-8")).hexdigest()[:8]
    title = '    table.cell(zzsc_tab, 0, 0, "%s  |  check %s", text_color = color.black, text_size = size.large)' % (label, build_id)
    lines = A[:title_at] + [title] + A[title_at:]
    too = [ln for ln in lines if len(ln) > MAX_LINE]
    if too:
        raise ValueError("a generated line is %d characters long (limit %d)" % (len(too[0]), MAX_LINE))
    return {"lines": lines, "build_id": build_id, "K": K, "B": B, "n_added": len(lines)}


PROBE_PLOTS = ['plot(zzsc_different >= 0 ? zzsc_different : na, title = "zzsc__different", display = display.data_window)',
               'plot(zzsc_different >= 0 ? zzsc_checked : na, title = "zzsc__checked", display = display.data_window)']
MAX_PLOTS_TOTAL = 64


def probe_plots(names: list) -> list:
    """The two summary plots, then one plot per key (index order) with its code (-1 identical, else first differing block * 100 + last differing block; na until the table has been computed). Total at most 64."""
    out = list(PROBE_PLOTS) + ['plot(zzsc_different >= 0 ? array.get(zzsc_fb, %d) : na, title = "zzsc__fb__%s", display = display.data_window)' % (k, nm) for k, nm in enumerate(names)]
    if len(out) > MAX_PLOTS_TOTAL:
        raise ValueError("probe script would carry %d plots (limit %d)" % (len(out), MAX_PLOTS_TOTAL))
    return out


# ====================================================================================================================================================== keys and check preparation
def _drop_reason(name: str, reason: str) -> dict:
    return {"name": name, "reason": reason}


def prepare_check(bars: dict, keys: list) -> dict:
    """bars: the candle dict (t in seconds, o h l c v); keys: list of {"name", "kind", "expr", "series"}. Keys whose series cannot be held exactly are left out with a reason.
    Returns names (candles first), kinds, exprs, scales, acc, n, t0_ms, dropped."""
    t = np.asarray(bars["t"], dtype=np.int64)
    n = len(t)
    if n == 0 or int(t.max()) * 1000 >= SEALED_START_MS:
        raise ValueError("candles empty or reaching the sealed period")
    series = [np.asarray(bars[c], dtype=np.float64) for c in CANDLE_KEYS]
    names, kinds, exprs = list(CANDLE_NAMES), ["candle"] * 5, []
    dropped = []
    for kd in keys:
        s = np.asarray(kd["series"], dtype=np.float64)
        if len(s) != n:
            dropped.append(_drop_reason(kd["name"], "length %d, expected %d" % (len(s), n)))
            continue
        try:
            choose_scale(s)
        except ValueError as e:
            dropped.append(_drop_reason(kd["name"], str(e)))
            continue
        series.append(s)
        names.append(kd["name"])
        kinds.append(kd["kind"])
        exprs.append(kd["expr"])
    scales = [choose_scale(s) for s in series]
    acc = check_sums(series, scales)
    return {"names": names, "kinds": kinds, "exprs": exprs, "scales": scales, "acc": acc, "n": n, "t0_ms": int(t[0]) * 1000, "dropped": dropped,
            "block_t_ms": [int(t[b * L]) * 1000 for b in range(block_count(n))]}


def event_expr(expr: str, kind: str) -> str:
    return "((%s) ? 1 : 0)" % expr if kind == "event" else expr


def append_to_source(src_bytes: bytes, lines: list) -> str:
    """Source text byte for byte (same line ends), then the lines."""
    src = src_bytes.decode("utf-8")
    eol = "\r\n" if "\r\n" in src else "\n"
    text = src + ("" if src.endswith(("\n", "\r")) else eol) + eol.join(lines) + eol
    if not text.encode("utf-8").startswith(src_bytes):
        raise AssertionError("source prefix changed")
    return text


CALC_LIMIT_RE = re.compile(r"\bcalc_bars_count\s*=")


def source_gate(short: str, src: str, ver: int) -> None:
    if short in DEFERRED:
        raise Unsupported("%s: not in this pass: %s" % (short, DEFERRED[short]))
    if not MC.VERSION_RE.search(src):
        raise Unsupported("%s: the source has no version line (runs as version 1); not in this pass" % short)
    if ver not in (4, 5, 6):
        raise Unsupported("%s: Pine version %d is not handled" % (short, ver))
    code = "\n".join(l.split("//", 1)[0] for l in src.splitlines())
    if CALC_LIMIT_RE.search(code):
        raise Unsupported("%s: the source's own declaration sets `calc_bars_count`, so the platform calculates only the last bars of the chart (the chart now reaches into the sealed period); "
                          "the set of checked bars, N and T0 would depend on the chart's length on the owner's day. Needs the lead's decision" % short)


def rebuild_keys(short: str, bars: dict, tf: str, mintick: float, overrides: dict | None = None) -> tuple:
    """compute() with META defaults (+ tf_minutes / mintick where the rebuild takes them; same rules as compare_export). -> (list of key dicts for prepare_check, exposure info)."""
    mod = CE.load_rebuild(short)
    if mod is None:
        raise Unsupported("%s: no rebuild module" % short)
    meta, plots = MC.load_inputs(short)
    params = dict(meta.get("defaults", {}))
    notes = []
    if CE._accepts(mod, "tf_minutes"):
        params["tf_minutes"] = tf_minutes_of(tf)
        notes.append("tf_minutes=%g" % params["tf_minutes"])
    if CE._accepts(mod, "mintick"):
        params["mintick"] = mintick
        notes.append("mintick=%g" % mintick)
    params.update((overrides or {}).get(short, {}))
    out = mod.compute(bars, **params)
    ne = MC.detect_not_exposed(meta, plots)
    if sorted(ne) != sorted(MC.DOCUMENTED_NOT_EXPOSED.get(short, [])):
        raise ValueError("%s: constant-empty mappings %s differ from the documented list" % (short, sorted(ne)))
    keys, missing = [], []
    for k, spec in meta["outputs"].items():
        if k in ne:
            continue
        if k not in out:
            missing.append(k)
            continue
        if not MC.NAME_RE.match(k):
            raise ValueError("%s: key %r is not a plain word" % (short, k))
        e = plots[k].strip()
        if "\n" in e or not e:
            raise ValueError("%s: mapping of %r is empty or spans lines" % (short, k))
        kind = spec["kind"]
        keys.append({"name": k, "kind": kind, "expr": event_expr(e, kind), "series": np.asarray(out[k], dtype=np.float64)})
    if missing:
        raise ValueError("%s: compute() returned no value for %s" % (short, missing))
    return keys, {"not_exposed": ne, "params": notes}


def build_indicator(short: str, bars: dict, symbol: str, tf: str, mintick: float, overrides: dict | None = None) -> dict:
    meta, _ = MC.load_inputs(short)
    H.verify_source(meta)
    raw = Path(meta["source_file"]).read_bytes()
    src = raw.decode("utf-8")
    ver = MC.pine_version(src)
    if ver != int(meta["pine_version"]):
        raise ValueError("%s: version line says %d, META says %s" % (short, ver, meta["pine_version"]))
    source_gate(short, src, ver)
    keys, info = rebuild_keys(short, bars, tf, mintick, overrides)
    chk = prepare_check(bars, keys)
    label = "%s %s %s" % (short, symbol.split(":")[-1], tf)
    blk = render_block(ver, label, chk["names"], chk["exprs"], chk["scales"], chk["acc"], chk["n"], chk["t0_ms"])
    text = append_to_source(raw, blk["lines"])
    return {"name": short, "kind": "indicator", "version": ver, "label": label, "text": text, "chk": chk, "blk": blk, "not_exposed": info["not_exposed"], "params": info["params"],
            "source_lines": len(src.splitlines()), "src": src}


# ------------------------------------------------------------------------------------------------------------------------------------------------------ probes
PROBE_NAMES = {1: "probe_1", 2: "probe_2", 3: "probe_3", 4: "probe_ha"}


def probe_series(bars: dict) -> dict:
    t = np.asarray(bars["t"], dtype=np.int64)
    S = {"bi": np.arange(len(t), dtype=np.float64), "tm": t.astype(np.float64) * 1000.0, "t": t}
    for k in CANDLE_KEYS:
        S[k] = np.asarray(bars[k], dtype=np.float64)
    return S


MAX_PROBE_KEYS = MAX_PLOTS_TOTAL - len(PROBE_PLOTS) - 5          # candle keys come with every script
MINI = "probe_mini"
VSEP = "~"                                                       # base key ~ variant reading


def probe_groups(no: int) -> list:
    """Per probe of file `no`: (probe, [(key name, variant reading name or None)]); a probe with candidate readings gets one extra key per reading (same Pine expression)."""
    out = []
    for p in [p for p in PS.PROBES if p["file"] == no]:
        out.append((p, [(p["key"], None)] + [(p["key"] + VSEP + v, v) for v in p["variants"]]))
    return out


def probe_parts(no: int) -> list:
    """Greedy split of file `no` into parts of at most MAX_PROBE_KEYS keys; a probe stays together with its reading keys. -> list of lists of (probe, [(name, reading)])."""
    parts, cur, n = [], [], 0
    for g in probe_groups(no):
        if cur and n + len(g[1]) > MAX_PROBE_KEYS:
            parts.append(cur)
            cur, n = [], 0
        cur.append(g)
        n += len(g[1])
    if cur:
        parts.append(cur)
    return parts


def probe_set_names() -> list:
    """Names of all probe scripts: probe_1 .. probe_3, probe_ha (split into `a`, `b` .. when a set has more than MAX_PROBE_KEYS keys incl. reading keys), probe_mini."""
    out = []
    for no, base in PROBE_NAMES.items():
        parts = len(probe_parts(no))
        out += [base] if parts <= 1 else [base + "abcdefgh"[i] for i in range(parts)]
    return out + [MINI]


def _probe_defs(bars: dict, name: str) -> tuple:
    """-> (keys list, head lines before the block, variant key names, file no or None) for one probe script name."""
    S = probe_series(bars)
    if name == MINI:
        c, h, l = S["c"], S["h"], S["l"]
        spec = [("sma20", "ta.sma(close, 20)", T.sma(c, 20)), ("ema20", "ta.ema(close, 20)", T.ema(c, 20)), ("rsi14", "ta.rsi(close, 14)", T.rsi(c, 14)), ("atr14", "ta.atr(14)", T.atr(h, l, c, 14))]
        keys = [{"name": a, "kind": "float", "expr": b, "series": np.asarray(v, dtype=np.float64)} for a, b, v in spec]
        head = ["//@version=6", "// Self-check template test (own code): four plain built-ins. Table in the middle of the chart; no plot carries a market value.", 'indicator("self-check probe mini", overlay = true)', ""]
        return keys, head, [], None
    for no, base in PROBE_NAMES.items():
        if name == base or (name.startswith(base) and len(name) == len(base) + 1 and name[-1].isalpha()):
            parts = probe_parts(no)
            part = 0 if name == base else "abcdefgh".index(name[-1])
            D = PS.derived(S)
            keys, probes, vkeys = [], [], []
            for p, ks in parts[part]:
                probes.append(p)
                for nm, reading in ks:
                    fn = p["fn"] if reading is None else p["variants"][reading]
                    keys.append({"name": nm, "kind": "float" if reading is None else "reading", "expr": p["pine"], "series": np.asarray(fn(D), dtype=np.float64)})
                    if reading is not None:
                        vkeys.append(nm)
            head = ["//@version=6", "// Self-check of the platform's built-ins, probe set %s (own code). Table in the middle of the chart; no plot carries a market value." % name,
                    'indicator("self-check %s", overlay = true)' % name.replace("_", " "), ""]
            if no != 4:
                head += PS.PREAMBLE.split("\n")
                head += helper_lines([p["pine"] for p in probes])
                head.append("")
            return keys, head, vkeys, no
    raise ValueError("unknown probe script %r" % name)


def build_probe(name: str, bars: dict, symbol: str, tf: str) -> dict:
    keys, head, variants, no = _probe_defs(bars, name)
    if not keys:
        raise ValueError("no keys in probe %s" % name)
    chk = prepare_check(bars, keys)
    label = "%s %s %s" % (name, symbol.split(":")[-1], tf)
    blk = render_block(6, label, chk["names"], chk["exprs"], chk["scales"], chk["acc"], chk["n"], chk["t0_ms"], probe=True)
    plots = probe_plots(chk["names"])
    text = "\n".join(head + blk["lines"] + plots) + "\n"
    return {"name": name, "kind": "probe", "version": 6, "label": label, "text": text, "chk": chk, "blk": blk, "not_exposed": {}, "params": [], "variants": variants,
            "extra_lines": len(head) + len(plots), "n_plots": len(plots)}


# ====================================================================================================================================================== compact probe scripts (for the connection)
COMPACT_MAX_KEYS = 40           # keys per compact script besides the five candle keys
PACK = 25                        # keys per packed plot (3 ** 25 is far below 2 ** 53)
COMPACT_PER_LINE = 12
HANDED_OUT = {"sr_logreg": "9e8d44c0"}          # build ids already given to the owner (listed with the new id in the notes)


def compact_sums(values, scale: float) -> tuple:
    """(e_all, e_rest): sums of h over all checked bars / over the checked bars with index >= 256 (same h as the block sums). Whole numbers below 2**53 or ValueError."""
    h = bar_terms(values, scale)
    if float(np.sum(np.abs(h))) >= 2.0 ** 53:
        raise ValueError("sum of the check terms is not exact below 2**53")
    hl = h.tolist()
    a = 0.0
    for x in hl:
        a += x
    r = 0.0
    for x in hl[L:]:
        r += x
    return a, r


def compact_table(bars: dict, keys: list) -> dict:
    """keys: dicts {name, kind, expr, series, base (name of the primary key for a reading key, else None)}. Candles first. A reading key with exactly the same scale and sums as its primary is
    left out and recorded in same_as. Keys with an infinite value or sums that cannot be held exactly are left out (dropped)."""
    t = np.asarray(bars["t"], dtype=np.int64)
    n = len(t)
    if n == 0 or int(t.max()) * 1000 >= SEALED_START_MS:
        raise ValueError("candles empty or reaching the sealed period")
    rows, dropped, same_as, seen = [], [], {}, {}
    cand = [{"name": CANDLE_NAMES[i], "kind": "candle", "expr": CANDLE_EXPR[i], "series": np.asarray(bars[CANDLE_KEYS[i]], dtype=np.float64), "base": None} for i in range(5)]
    for kd in cand + list(keys):
        s = np.asarray(kd["series"], dtype=np.float64)
        if len(s) != n:
            dropped.append(_drop_reason(kd["name"], "length %d, expected %d" % (len(s), n)))
            continue
        try:
            sc = choose_scale(s)
            ea, er = compact_sums(s, sc)
        except ValueError as e:
            dropped.append(_drop_reason(kd["name"], str(e)))
            continue
        if kd["base"] is not None and kd["base"] in seen and seen[kd["base"]] == (sc, ea, er):
            same_as[kd["name"]] = kd["base"]
            continue
        seen[kd["name"]] = (sc, ea, er)
        rows.append({"name": kd["name"], "kind": kd["kind"], "expr": kd["expr"], "scale": sc, "e_all": ea, "e_rest": er, "base": kd["base"]})
    return {"rows": rows, "dropped": dropped, "same_as": same_as, "n": n, "t0_ms": int(t[0]) * 1000}


def render_compact(no: str, head: list, rows: list, n: int, t0_ms: int) -> dict:
    """Compact script text (version 6, no table, no names array, no block arrays). rows: the five candle rows first, then the keys. -> {"text", "build_id", "K", "J", "lines"}"""
    K = len(rows)
    if [r["name"] for r in rows[:5]] != CANDLE_NAMES:
        raise ValueError("candle rows must come first")
    if K - 5 > COMPACT_MAX_KEYS:
        raise ValueError("%d keys in one compact script (limit %d)" % (K - 5, COMPACT_MAX_KEYS))
    J = -(-K // PACK)
    A = []
    A += ["//@version=6", 'indicator("self-check probe compact %s", overlay = true)' % no, "// compact self-check (own code): %d bars, %d keys, packed result plots zzsc__pack0.." % (n, K)]
    A += list(head)
    A += ["var int zzsc_K = %d" % K, "var float[] zzsc_all = array.new_float(%d, 0.0)" % K, "var float[] zzsc_rest = array.new_float(%d, 0.0)" % K, "var float[] zzsc_ea = array.new_float(0)",
          "var float[] zzsc_er = array.new_float(0)", "var float[] zzsc_sc = array.new_float(0)", "var float[] zzsc_pack = array.new_float(%d, 0.0)" % J, "var int zzsc_n = 0",
          "var int zzsc_checked = 0", "var int zzsc_t0 = 0", "var bool zzsc_done = false", "if barstate.isfirst", "    zzsc_t0 := time"]
    for arr, key in (("zzsc_ea", "e_all"), ("zzsc_er", "e_rest"), ("zzsc_sc", "scale")):
        A += _chunks("    array.concat(%s, array.from(" % arr, [fmt_num(r[key]) for r in rows], "))", COMPACT_PER_LINE)
    for k, r in enumerate(rows):
        A.append("float zzsc_v%d = %s" % (k, r["expr"]))
    A += ["bool zzsc_in = time < %d" % SEALED_START_MS, "zzsc_add(int zzsc_pk, float zzsc_pv, bool zzsc_pu) =>", "    if zzsc_pu",
          "        float zzsc_w = (bar_index %% %d) + 1" % WMOD,
          "        float zzsc_h = na(zzsc_pv) ? %s * zzsc_w : math.floor(zzsc_pv * array.get(zzsc_sc, zzsc_pk) + 0.5) * zzsc_w" % fmt_num(EMPTY_H),
          "        array.set(zzsc_all, zzsc_pk, array.get(zzsc_all, zzsc_pk) + zzsc_h)", "        if bar_index >= %d" % L,
          "            array.set(zzsc_rest, zzsc_pk, array.get(zzsc_rest, zzsc_pk) + zzsc_h)", "    true", "if zzsc_in", "    zzsc_n := zzsc_n + 1"]
    for k in range(K):
        A.append("zzsc_add(%d, zzsc_v%d, zzsc_in)" % (k, k))
    A += ["if barstate.islast or barstate.islastconfirmedhistory", "    array.fill(zzsc_pack, 0.0)", "    float zzsc_m = 1.0", "    for zzsc_kk = 0 to zzsc_K - 1",
          "        float zzsc_da = array.get(zzsc_all, zzsc_kk) - array.get(zzsc_ea, zzsc_kk)", "        float zzsc_dr = array.get(zzsc_rest, zzsc_kk) - array.get(zzsc_er, zzsc_kk)",
          "        float zzsc_cd = zzsc_dr != 0 ? 2.0 : (zzsc_da != 0 ? 1.0 : 0.0)", "        if zzsc_kk %% %d == 0" % PACK, "            zzsc_m := 1.0", "        int zzsc_pj = int(zzsc_kk / %d)" % PACK,
          "        array.set(zzsc_pack, zzsc_pj, array.get(zzsc_pack, zzsc_pj) + zzsc_cd * zzsc_m)", "        zzsc_m := zzsc_m * 3.0", "    zzsc_checked := zzsc_n", "    zzsc_done := true",
          'plot(zzsc_done ? zzsc_checked : na, title = "zzsc__checked", display = display.data_window)',
          'plot(zzsc_done ? zzsc_t0 / 1000 : na, title = "zzsc__t0", display = display.data_window)',
          'plot(zzsc_done ? bar_index + 1 : na, title = "zzsc__bars", display = display.data_window)']
    A += ['plot(zzsc_done ? array.get(zzsc_pack, %d) : na, title = "zzsc__pack%d", display = display.data_window)' % (j, j) for j in range(J)]
    too = [ln for ln in A if len(ln) > MAX_LINE]
    if too:
        raise ValueError("a generated line is %d characters long (limit %d)" % (len(too[0]), MAX_LINE))
    text = "\n".join(A) + "\n"
    return {"text": text, "build_id": hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], "K": K, "J": J, "lines": len(A), "bytes": len(text.encode("utf-8"))}


def pack_codes(codes: list) -> list:
    """Per packed plot j: sum(code_i * 3 ** (i - 25 * j)) over keys 25 j .. 25 j + 24 (exact whole numbers)."""
    out = []
    for j in range(-(-len(codes) // PACK)):
        out.append(float(sum(int(c) * 3 ** i for i, c in enumerate(codes[j * PACK:(j + 1) * PACK]))))
    return out


def unpack_codes(packs: list, K: int) -> list:
    """Inverse of pack_codes (K keys)."""
    codes = []
    for j, v in enumerate(packs):
        x = int(round(float(v)))
        for i in range(min(PACK, K - j * PACK)):
            codes.append(x % 3)
            x //= 3
    return codes


def compact_codes_expected(acc_platform_all, acc_platform_rest, e_all, e_rest) -> list:
    """What the script computes per key: 2 if the rest sums differ, 1 if only the all-bars sums differ, else 0 (used in tests)."""
    return [2 if (r - er) != 0 else (1 if (a - ea) != 0 else 0) for a, r, ea, er in zip(acc_platform_all, acc_platform_rest, e_all, e_rest)]


def _file_keys(D: dict, no: int) -> list:
    out = []
    for p, ks in probe_groups(no):
        for nm, reading in ks:
            fn = p["fn"] if reading is None else p["variants"][reading]
            out.append({"name": nm, "kind": "float" if reading is None else "reading", "expr": p["pine"], "series": np.asarray(fn(D), dtype=np.float64), "base": None if reading is None else p["key"], "probe": p})
    return out


def helper_lines(exprs: list) -> list:
    """Helper tuple lines of probe_spec that the key expressions reference: any `supt` -> both supertrend tuple lines; any `macd_` -> the macd tuple line."""
    out = []
    if any("supt" in e for e in exprs):
        out += PS.PINE_EXTRA["supt"].split("\n")
    if any("macd_" in e for e in exprs):
        out += PS.PINE_EXTRA["macd"].split("\n")
    return out


def _compact_head(exprs: list) -> list:
    return list(PS.PREAMBLE.split("\n")) + helper_lines(exprs)


def build_compact_scripts(bars: dict, symbol: str, tf: str) -> list:
    """probe_c1 .. (files 1, 2, 3 in probe_spec order, at most 120 keys per script, a key stays with its readings) and probe_cha (the Heikin-Ashi probe on its own)."""
    D = PS.derived(probe_series(bars))
    allkeys = []
    for no in (1, 2, 3):
        allkeys += _file_keys(D, no)
    tab = compact_table(bars, allkeys)                                  # candles + every key, duplicates / infinities handled once
    by = {r["name"]: r for r in tab["rows"][5:]}
    same_as = tab["same_as"]
    dropped = tab["dropped"]
    # groups in spec order: primary key + its kept readings
    groups = []
    for no in (1, 2, 3):
        for p, ks in probe_groups(no):
            g = [by[nm] for nm, _ in ks if nm in by]
            if g:
                groups.append((p, g))
    parts, cur, cnt = [], [], 0
    for p, g in groups:
        if cur and cnt + len(g) > COMPACT_MAX_KEYS:
            parts.append(cur)
            cur, cnt = [], 0
        cur.append((p, g))
        cnt += len(g)
    if cur:
        parts.append(cur)
    out = []

    def finish(name, head, rows, probes_names):
        c = render_compact(name.replace("probe_c", ""), head, rows, tab["n"], tab["t0_ms"])
        c.update({"name": name, "kind": "compact", "version": 6, "rows": rows, "label": "%s %s %s" % (name, symbol.split(":")[-1], tf), "n": tab["n"], "t0_ms": tab["t0_ms"],
                  "dropped": [d for d in dropped if d["name"] in probes_names], "same_as": {k: v for k, v in same_as.items() if k in probes_names}, "not_exposed": {}, "params": [], "variants": []})
        return c

    cands = tab["rows"][:5]
    for i, part in enumerate(parts, 1):
        probes = [p for p, _ in part]
        rows = cands + [r for _, g in part for r in g]
        names = {nm for p, ks in ((p, probe_groups_of(p)) for p in probes) for nm, _ in ks}
        out.append(finish("probe_c%d" % i, _compact_head([r["expr"] for r in rows]), rows, names))
    # Heikin-Ashi probe: its own script, request line as in the existing probe
    keysha = _file_keys(D, 4)
    tha = compact_table(bars, keysha)
    names = {k["name"] for k in keysha}
    c = render_compact("ha", [], tha["rows"], tha["n"], tha["t0_ms"])
    c.update({"name": "probe_cha", "kind": "compact", "version": 6, "rows": tha["rows"], "label": "probe_cha %s %s" % (symbol.split(":")[-1], tf), "n": tha["n"], "t0_ms": tha["t0_ms"],
              "dropped": [d for d in tha["dropped"] if d["name"] in names], "same_as": tha["same_as"], "not_exposed": {}, "params": [], "variants": []})
    out.append(c)
    return out


def build_compact_custom(name: str, wanted: list, bars: dict, symbol: str, tf: str) -> dict:
    """One compact script from chosen probe keys (primary key names of probe_spec; each comes with its candidate readings), in the order given. For small targeted runs on the connection.
    name must start with `probe_x`. Unknown key names are refused."""
    if not name.startswith("probe_x"):
        raise ValueError("a custom compact script is named probe_x<something>")
    D = PS.derived(probe_series(bars))
    allkeys = []
    for no in (1, 2, 3):
        allkeys += _file_keys(D, no)
    known = {k["probe"]["key"] for k in allkeys}
    missing = [w for w in wanted if w not in known]
    if missing or len(set(wanted)) != len(wanted):
        raise ValueError("unknown or repeated probe keys: %s" % ", ".join(missing or wanted))
    keys = [k for w in wanted for k in allkeys if k["probe"]["key"] == w]
    tab = compact_table(bars, keys)
    rows = tab["rows"]
    c = render_compact(name.replace("probe_", ""), _compact_head([r["expr"] for r in rows]), rows, tab["n"], tab["t0_ms"])
    c.update({"name": name, "kind": "compact", "version": 6, "rows": rows, "label": "%s %s %s" % (name, symbol.split(":")[-1], tf), "n": tab["n"], "t0_ms": tab["t0_ms"],
              "dropped": tab["dropped"], "same_as": tab["same_as"], "not_exposed": {}, "params": [], "variants": []})
    return c


def write_compact_custom(name: str, wanted: list, symbol: str = DEFAULT_SYMBOL, tf: str = DEFAULT_TF, out_dir: Path | None = None, _allow_any_dir: bool = False, bars: dict | None = None) -> dict:
    out_dir = check_out_dir(out_dir, _allow_any_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    c = build_compact_custom(name, wanted, bars if bars is not None else tv_candles.load(symbol, tf), symbol, tf)
    base = out_name(c, symbol, tf)
    (out_dir / (base + ".txt")).write_bytes(c["text"].encode("utf-8"))
    (out_dir / (base + ".expect.json")).write_text(json.dumps(expect_json_compact(c, symbol, tf), indent=1), encoding="utf-8")
    return c


def probe_groups_of(p: dict) -> list:
    return [(p["key"], None)] + [(p["key"] + VSEP + v, v) for v in p["variants"]]


def expect_json_compact(c: dict, symbol: str, tf: str) -> dict:
    rows = c["rows"]
    return {"name": c["name"], "label": c["label"], "symbol": symbol, "tf": tf, "pine_version": 6, "build_id": c["build_id"], "compact": True, "N": c["n"], "T0_ms": c["t0_ms"], "K": c["K"], "J": c["J"],
            "pack": PACK, "first_rest_bar": L, "sealed_start_ms": SEALED_START_MS, "names": [r["name"] for r in rows], "kinds": [r["kind"] for r in rows], "scales": [r["scale"] for r in rows],
            "e_all": [r["e_all"] for r in rows], "e_rest": [r["e_rest"] for r in rows], "bases": [r["base"] for r in rows], "same_as": c["same_as"], "dropped": c["dropped"], "vsep": VSEP,
            "bytes": c["bytes"], "lines_added": c["lines"]}


def format_read_compact(expect: dict, values: dict) -> str:
    """Decodes the packed plots (title -> number) of a compact script: per key identical / differs only in the first 256 bars / differs later too; readings grouped under their key."""
    names, K = expect["names"], expect["K"]
    packs = [values.get("zzsc__pack%d" % j) for j in range(expect["J"])]
    Lz = ["%s  (compact, build id %s, N %d, K %d)" % (expect["label"], expect["build_id"], expect["N"], K)]
    ck = values.get("zzsc__checked")
    Lz.append("bars checked (platform): %s (expected %d)%s" % ("no value" if ck is None else "%g" % ck, expect["N"], "" if ck is None or int(ck) == expect["N"] else "   <-- DIFFERENT NUMBER OF BARS"))
    if ck is None:
        Lz.append("NO RESULT: no value for zzsc__checked")
        return "\n".join(Lz)
    t0 = values.get("zzsc__t0")
    if int(ck) != expect["N"] or (t0 is not None and int(round(float(t0))) != expect["T0_ms"] // 1000):
        Lz.append("VOID RUN: the platform calculated on another history (checked %d of %d bars, first bar %s)" % (int(ck), expect["N"], "unknown" if t0 is None else _utc_day(int(round(float(t0))) * 1000)))
        return "\n".join(Lz)
    if any(p is None or (isinstance(p, float) and math.isnan(p)) for p in packs):
        Lz.append("no value returned for: %s" % ", ".join("zzsc__pack%d" % j for j, p in enumerate(packs) if p is None or (isinstance(p, float) and math.isnan(p))))
        return "\n".join(Lz)
    codes = dict(zip(names, unpack_codes(packs, K)))
    text = {0: "identical", 1: "differs only in the first %d bars" % expect["first_rest_bar"], 2: "differs later too"}
    vsep = expect.get("vsep", VSEP)
    same = expect.get("same_as", {})
    n_bad = 0
    for nm in names:
        if codes[nm] != 0:
            n_bad += 1
    for nm in names:
        if expect["bases"][names.index(nm)] is not None:
            continue
        Lz.append("%-22s %s" % (nm, text[codes[nm]]))
        reads = [(x, expect["bases"][i]) for i, x in enumerate(names) if expect["bases"][i] == nm]
        dups = [v for v, b in same.items() if b == nm]
        if reads or dups:
            ident = []
            if codes[nm] == 0:
                ident.append("primary")
            for x, _ in reads:
                Lz.append("    %-26s %s" % (x[len(nm):], text[codes[x]]))
                if codes[x] == 0:
                    ident.append(x[len(nm) + len(vsep):])
            for v in dups:
                Lz.append("    %-26s same values as the primary (not sent) -> %s" % (v[len(nm):], text[codes[nm]]))
                if codes[nm] == 0:
                    ident.append(v[len(nm) + len(vsep):])
            if len(ident) == 1:
                Lz.append("    -> platform follows: %s%s" % (ident[0], "" if ident[0] == "primary" else " (the base's present reading is NOT the platform's)"))
            elif ident:
                Lz.append("    -> identical for: %s" % ", ".join(ident))
            else:
                Lz.append("    -> no listed reading is identical")
    if expect.get("dropped"):
        Lz.append("not checked (left out when built): %s" % ", ".join(d["name"] for d in expect["dropped"]))
    Lz.append("SUMMARY: %d of %d sent keys not identical" % (n_bad, K))
    return "\n".join(Lz)


# ====================================================================================================================================================== risks (own text heuristic)
def risk_list(c: dict) -> list:
    """Compile risks of the appended lines as (score, text), most risky first (nothing was compiled; no compiler is available)."""
    v = c["version"]
    r = []
    if v == 4:
        r.append((90, "version-4 wording: untyped array declarations (`var zzsc_acc = array.new_float(..)`) and an untyped function signature `zzsc_add(k, v, use)` replace the template's typed ones, "
                      "because typed `float[]` declarations and typed parameters are not certain to exist in version 4; one `array.push` per expectation value (hundreds of lines); `tostring` / `floor` without namespace"))
    else:
        r.append((60, "typed function signature `zzsc_add(int k, float v, bool use)` (as in the template) in a version-%d script" % v))
        r.append((50, "`array.concat(zzsc_exp, array.from(..))` with up to %d numbers per call in the `barstate.isfirst` block (an argument-count limit of `array.from` is not known here)" % c["blk"]["B"]))
    r.append((65, "`zzsc_add(..)` is a user function whose body does `array.set` on a global array; it is called once per key and bar at global scope and its return value (`true`) is unused"))
    r.append((50, "the appended global-scope lines `float zzsc_v<k> = <expression>` repeat the mapping expressions of the manual copies; one the platform refuses at global scope stops the whole script"))
    r.append((45, "table text cell holding up to 14 lines (a cell text length limit is not known here)"))
    r.append((40, "`year(bt)` / `month(bt)` are read in the chart's exchange time zone; the month shown can be one off at a month boundary"))
    r.append((35, "`tostring(fd)` shows the platform's default float format of a weighted block difference: a hint of size only"))
    r.append((50, "the check assumes the chart's first bar is the first prepared candle (1999-01-03 for the held EURUSD 1D file); a chart with other history length shows `CANDLES DIFFER` by design"))
    r.append((40, "a rebuilt value that sits within float noise of a rounding boundary of floor(v * s + 0.5) would flag one block although both agree to 8 digits"))
    if c["kind"] == "probe":
        r.append((55, "plots of the form `barstate.islast ? <int> : na` (integer / na ternary in a plot argument), %d plots in this script" % c["n_plots"]))
        r.append((40, "`var int[] zzsc_fb` set inside the key loop (`array.set(zzsc_fb, k, fb)`) and read in plots on the last bar"))
        r.append((45, "version 6 for probe expressions written in version-5 style: built-in behaviour may differ in version 6 from the version the held sources use"))
        if c["name"] == "probe_ha":
            r.append((60, "`request.security(ticker.heikinashi(..))` evaluated in global scope on every bar (line kept as in the existing probe)"))
        if c.get("variants"):
            r.append((40, "%d extra keys `<key>~<reading>` (same Pine expression, python value of another candidate reading) with `~` and `=` inside the plot title / key name; if the platform refuses such a title, rename with `__alt__` in VSEP" % len(c["variants"])))
        r.append((30, "all probe plots are gated by `zzsc_different >= 0` (set inside the last-bar block; compiled on the platform for probe_mini)"))
    return sorted(r, key=lambda x: -x[0])


# ====================================================================================================================================================== output
def check_out_dir(out_dir: Path | None, _allow_any_dir: bool = False) -> Path:
    """Same guard as manual_copy: never inside the repository; without `_allow_any_dir` only the private selfcheck folder."""
    out_dir = Path(out_dir) if out_dir is not None else SELFCHECK_DIR
    MC.check_out_dir(out_dir, True)                                   # refuses the repository
    if not _allow_any_dir and out_dir.resolve() != SELFCHECK_DIR.resolve():
        raise ValueError("output goes only to %s" % SELFCHECK_DIR)
    return out_dir


def out_name(c: dict, symbol: str, tf: str) -> str:
    return "%s__%s_%s" % (c["name"], symbol.split(":")[-1], tf)


def expect_json(c: dict, symbol: str, tf: str) -> dict:
    chk, blk = c["chk"], c["blk"]
    return {"name": c["name"], "label": c["label"], "symbol": symbol, "tf": tf, "pine_version": c["version"], "build_id": blk["build_id"], "N": chk["n"], "T0_ms": chk["t0_ms"], "L": L, "B": blk["B"], "K": blk["K"],
            "sealed_start_ms": SEALED_START_MS, "names": chk["names"], "kinds": chk["kinds"], "scales": chk["scales"], "acc": [[float(x) for x in row] for row in chk["acc"]],
            "dropped": chk["dropped"], "lines_added": blk["n_added"], "block_t_ms": chk["block_t_ms"], "vsep": VSEP}


def render_notes(done: list, skipped: list, symbol: str, tf: str) -> str:
    comp = [c for c in done if c["kind"] == "compact"]
    done = [c for c in done if c["kind"] != "compact"]
    Lz = ["# Notes for the lead: self-check scripts (private; names source details)", "",
          "Generated by `selfcheck.py` for %s %s. Nothing was compiled or run on the platform (no compiler here): every statement about the platform below is unverified." % (symbol, tf), "",
          "Check-sum definition: see the module text of `research/p3_videoset_d/selfcheck.py` (block length %d, weight (i %% %d) + 1, empty value 987654321.0 * w, scale by key)." % (L, WMOD), "",
          "## Built (%d)" % len(done), "", "| file | K (keys incl. 5 candles) | B (blocks) | lines added | build id | keys left out |", "|---|---|---|---|---|---|"]
    for c in done:
        lo = [k for k in c["not_exposed"]] + [d["name"] for d in c["chk"]["dropped"]]
        Lz.append("| `%s.txt` | %d | %d | %d | %s | %s |" % (out_name(c, symbol, tf), c["blk"]["K"], c["blk"]["B"], c["blk"]["n_added"], c["blk"]["build_id"], ", ".join(lo) if lo else "-"))
    if any(c["name"] in HANDED_OUT for c in done):
        Lz += ["", "Build ids already handed out: " + "; ".join("%s %s -> now %s (renamed local names, rule F)" % (c["name"], HANDED_OUT[c["name"]], c["blk"]["build_id"]) for c in done if c["name"] in HANDED_OUT)]
    if comp:
        Lz += ["", "## Compact probe scripts for the connection (%d)" % len(comp), "",
               "Two expected numbers per key (sum over all checked bars, sum over bars with index >= %d), result code per key 0 / 1 / 2 packed 25 keys to a plot (`zzsc__pack<j>`), plus `zzsc__checked`. "
               "Read with `selfcheck read <name> <values.json>`." % L, "", "| script | K (incl. 5 candles) | packed plots | lines | size (bytes) | build id | readings equal to their primary (not sent) | keys left out |", "|---|---|---|---|---|---|---|---|"]
        for c in comp:
            Lz.append("| `%s.txt` | %d | %d | %d | %d | %s | %s | %s |" % (out_name(c, symbol, tf), c["K"], c["J"], c["lines"], c["bytes"], c["build_id"], ", ".join(sorted(c["same_as"])) or "-", ", ".join(d["name"] for d in c["dropped"]) or "-"))
    Lz += ["", "## Keys left out and why", ""]
    any_out = False
    for c in done:
        for k, why in c["not_exposed"].items():
            Lz.append("- %s / `%s`: %s" % (c["name"], k, why))
            any_out = True
        for d in c["chk"]["dropped"]:
            Lz.append("- %s / `%s`: %s" % (c["name"], d["name"], d["reason"]))
            any_out = True
    if not any_out:
        Lz.append("- none")
    Lz += ["", "## Not built", ""]
    for s, why in skipped:
        Lz.append("- **%s**: %s" % (s, why))
    if not skipped:
        Lz.append("- none")
    Lz += ["", "## Compile risks of the appended lines, most risky first", ""]
    seen = {}
    for c in done:
        for sc, txt in risk_list(c):
            seen.setdefault((sc, txt[:60]), (sc, txt, []))[2].append(c["name"])
    n = 0
    for sc, txt, who in sorted(seen.values(), key=lambda x: -x[0]):
        n += 1
        Lz.append("%d. [%d] %s  (applies to: %s)" % (n, sc, txt, ", ".join(who) if len(who) <= 6 else "%d scripts" % len(who)))
    if comp:
        Lz += ["", "## Compact scripts: extra compile risks", "",
               "- `array.fill(zzsc_pack, 0.0)` and `array.concat(.., array.from(..))` with up to %d numbers per line; the packed plots hold whole numbers up to 3^25 (about 8.5e11) as floats." % COMPACT_PER_LINE,
               "- code per key is computed with nested conditional expressions on floats (`zzsc_dr != 0 ? 2.0 : (zzsc_da != 0 ? 1.0 : 0.0)`); `zzsc_m` is a local float modified inside a loop with `:=`.",
               "- `zzsc_done` is a `var bool` set in the last-bar block; the plots are gated by it. No table: the two-sum check cannot say in which block a difference starts."]
    Lz += ["", "## Per file", ""]
    for c in done:
        Lz.append("### %s (version %d, label `%s`)" % (c["name"], c["version"], c["label"]))
        Lz.append("- K %d, B %d, N %d, T0 %d ms, lines added %d, build id %s%s" % (c["blk"]["K"], c["blk"]["B"], c["chk"]["n"], c["chk"]["t0_ms"], c["blk"]["n_added"], c["blk"]["build_id"],
                                                                                  "" if c["kind"] == "indicator" else " (own script, %d lines before the block and plots)" % c["extra_lines"]))
        if c["params"]:
            Lz.append("- rebuild parameters set by the builder: %s" % ", ".join(c["params"]))
        Lz.append("")
    return "\n".join(Lz)


def build_all(out_dir: Path | None = None, only: list | None = None, symbol: str = DEFAULT_SYMBOL, tf: str = DEFAULT_TF, mintick: float = DEFAULT_MINTICK, _allow_any_dir: bool = False,
              verbose: bool = True) -> dict:
    out_dir = check_out_dir(out_dir, _allow_any_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    bars = tv_candles.load(symbol, tf)
    done, skipped = [], []
    pnames = probe_set_names()
    todo = [("ind", s) for s in (only or MC.SHORTS) if not s.startswith("probe")]
    todo += [("probe", s) for s in (pnames if only is None else [x for x in only if x in pnames])]
    compact = []
    if only is None or any(x.startswith("probe_c") for x in only):
        compact = [c for c in build_compact_scripts(bars, symbol, tf) if only is None or c["name"] in only]
        todo += [("compact", c["name"]) for c in compact]
    cby = {c["name"]: c for c in compact}
    for kind, what in todo:
        name = what
        try:
            c = build_indicator(what, bars, symbol, tf, mintick) if kind == "ind" else (build_probe(what, bars, symbol, tf) if kind == "probe" else cby[what])
        except Unsupported as e:
            skipped.append((name, str(e)))
            if verbose:
                print("%-16s SKIPPED: %s" % (name, e))
            continue
        except Exception as e:                                       # a failing rebuild is reported, not a crash
            skipped.append((name, "%s: %s" % (type(e).__name__, e)))
            if verbose:
                print("%-16s SKIPPED (error): %s: %s" % (name, type(e).__name__, e))
            continue
        base = out_name(c, symbol, tf)
        (out_dir / (base + ".txt")).write_bytes(c["text"].encode("utf-8"))
        (out_dir / (base + ".expect.json")).write_text(json.dumps(expect_json_compact(c, symbol, tf) if c["kind"] == "compact" else expect_json(c, symbol, tf), indent=1), encoding="utf-8")
        done.append(c)
        if c["kind"] == "compact":
            if verbose:
                print("%-16s version 6  K %3d  packed plots %d  bytes %6d  build id %s  readings equal to their primary (not sent): %d  left out: %s" % (
                    name, c["K"], c["J"], c["bytes"], c["build_id"], len(c["same_as"]), ",".join(d["name"] for d in c["dropped"]) or "-"))
            continue
        if verbose:
            print("%-16s version %d  K %2d  B %2d  lines added %3d  build id %s%s" % (name, c["version"], c["blk"]["K"], c["blk"]["B"], c["blk"]["n_added"], c["blk"]["build_id"],
                                                                                    "  left out: " + ",".join(list(c["not_exposed"]) + [d["name"] for d in c["chk"]["dropped"]]) if (c["not_exposed"] or c["chk"]["dropped"]) else ""))
    if only is None:
        (out_dir / "NOTES_FOR_LEAD.md").write_text(render_notes(done, skipped, symbol, tf), encoding="utf-8")
    return {"done": done, "skipped": skipped, "out_dir": out_dir}


def explain(name: str, symbol: str = DEFAULT_SYMBOL, tf: str = DEFAULT_TF, out_dir: Path | None = None) -> str:
    d = Path(out_dir) if out_dir is not None else SELFCHECK_DIR
    p = d / ("%s__%s_%s.expect.json" % (name, symbol.split(":")[-1], tf))
    if not p.is_file():
        raise FileNotFoundError("no expectation file %s (run `build` first)" % p)
    j = json.loads(p.read_text(encoding="utf-8"))
    Lz = ["%s  (label %s, build id %s, Pine version %d)" % (j["name"], j["label"], j["build_id"], j["pine_version"]),
          ("N %d bars from T0 %d ms, compact form (sums over all bars and over bars from index %d), K %d" % (j["N"], j["T0_ms"], j["first_rest_bar"], j["K"])) if j.get("compact") else
          ("N %d bars from T0 %d ms, block length %d, B %d, K %d" % (j["N"], j["T0_ms"], j["L"], j["B"], j["K"])), "%4s %-24s %-8s %12s" % ("idx", "key", "kind", "scale")]
    for i, (nm, kd, sc) in enumerate(zip(j["names"], j["kinds"], j["scales"])):
        Lz.append("%4d %-24s %-8s %12s" % (i, nm, kd, fmt_num(sc)))
    for dr in j.get("dropped", []):
        Lz.append("left out: %s (%s)" % (dr["name"], dr["reason"]))
    return "\n".join(Lz)


def _utc_day(ms: int) -> str:
    from datetime import datetime, timezone
    return datetime.fromtimestamp(ms / 1000.0, timezone.utc).strftime("%Y-%m-%d")


def format_read(expect: dict, values: dict) -> str:
    """Reads the plot values the connection returned for a probe script (title -> number) against the expectation file: per key identical / differs in blocks fb..lb (with the dates of those
    blocks, UTC); reading keys `<key>~<reading>` are grouped under their base key, with the list of readings that are identical."""
    if expect.get("compact"):
        return format_read_compact(expect, values)
    names, bt, B = expect["names"], expect["block_t_ms"], expect["B"]
    vsep = expect.get("vsep", VSEP)
    Lz = ["%s  (build id %s, N %d, B %d, K %d)" % (expect["label"], expect["build_id"], expect["N"], B, expect["K"])]
    d, ck = values.get("zzsc__different"), values.get("zzsc__checked")
    Lz.append("keys different (platform): %s    bars checked (platform): %s (expected %d)%s" % (
        "no value" if d is None else "%g" % d, "no value" if ck is None else "%g" % ck, expect["N"], "" if ck is None or int(ck) == expect["N"] else "   <-- DIFFERENT NUMBER OF BARS"))

    def state(nm):
        v = values.get("zzsc__fb__" + nm)
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return None, "no value returned"
        c = int(round(float(v)))
        if c < 0:
            return True, "identical"
        fb, lb = c // 100, c % 100
        if fb >= B or lb >= B or lb < fb:
            return False, "code %d does not decode (B = %d)" % (c, B)
        return False, "DIFFERS in blocks %d..%d (%s .. %s)" % (fb, lb, _utc_day(bt[fb]), _utc_day(bt[lb]))

    bases = [nm for nm in names if vsep not in nm]
    for nm in bases:
        ok, txt = state(nm)
        Lz.append("%-22s %s" % (nm, txt))
        reads = [x for x in names if x.startswith(nm + vsep)]
        if reads:
            same = []
            for x in reads:
                okx, tx = state(x)
                Lz.append("    %-26s %s" % (x[len(nm):], tx))
                if okx:
                    same.append(x[len(nm) + len(vsep):])
            Lz.append("    -> %s" % (("platform follows: %s" % ", ".join(same)) if same else "no listed reading is identical") + ("   (primary reading identical)" if ok else
                      (" (the base's present reading is NOT the platform's)" if len(same) == 1 else "")))
    dropped = [x["name"] for x in expect.get("dropped", [])]
    if dropped:
        Lz.append("not checked (left out when built): %s" % ", ".join(dropped))
    missing = [t for t in values if t.startswith("zzsc__fb__") and t[len("zzsc__fb__"):] not in names]
    if missing:
        Lz.append("titles not in the expectation file: %s" % ", ".join(missing))
    n_bad = sum(1 for nm in names if state(nm)[0] is False)
    Lz.append("SUMMARY: %d of %d keys differ (keys counted with their reading keys; reading keys are expected to differ when the primary reading is the right one)" % (n_bad, len(names)))
    return "\n".join(Lz)


def read_values(name: str, values_file, symbol: str = DEFAULT_SYMBOL, tf: str = DEFAULT_TF, out_dir: Path | None = None) -> str:
    d = Path(out_dir) if out_dir is not None else SELFCHECK_DIR
    p = d / ("%s__%s_%s.expect.json" % (name, symbol.split(":")[-1], tf))
    if not p.is_file():
        raise FileNotFoundError("no expectation file %s (run `build` first)" % p)
    values = json.loads(Path(values_file).read_text(encoding="utf-8"))
    if not isinstance(values, dict):
        raise ValueError("the values file must hold one JSON object {title: number}")
    return format_read(json.loads(p.read_text(encoding="utf-8")), values)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--only", help="comma separated shorts / probe names (no notes file when given)")
    b.add_argument("--symbol", default=DEFAULT_SYMBOL)
    b.add_argument("--tf", default=DEFAULT_TF)
    b.add_argument("--mintick", type=float, default=DEFAULT_MINTICK)
    r = sub.add_parser("read")
    r.add_argument("name")
    r.add_argument("values", help="JSON file {plot title: value} as returned by the connection")
    r.add_argument("--symbol", default=DEFAULT_SYMBOL)
    r.add_argument("--tf", default=DEFAULT_TF)
    x = sub.add_parser("custom", help="one compact script from chosen probe keys, for a small targeted run")
    x.add_argument("name", help="probe_x<something>")
    x.add_argument("keys", help="comma separated primary key names of probe_spec")
    x.add_argument("--symbol", default=DEFAULT_SYMBOL)
    x.add_argument("--tf", default=DEFAULT_TF)
    e = sub.add_parser("explain")
    e.add_argument("name")
    e.add_argument("--symbol", default=DEFAULT_SYMBOL)
    e.add_argument("--tf", default=DEFAULT_TF)
    a = ap.parse_args(argv)
    if a.cmd == "build":
        build_all(None, a.only.split(",") if a.only else None, a.symbol, a.tf, a.mintick)
        return 0
    if a.cmd == "read":
        print(read_values(a.name, a.values, a.symbol, a.tf))
        return 0
    if a.cmd == "custom":
        c = write_compact_custom(a.name, a.keys.split(","), a.symbol, a.tf)
        print("%-16s version 6  K %3d  packed plots %d  bytes %6d  build id %s  readings equal to their primary (not sent): %d  left out: %s" % (
            c["name"], c["K"], c["J"], c["bytes"], c["build_id"], len(c["same_as"]), ",".join(d["name"] for d in c["dropped"]) or "-"))
        return 0
    print(explain(a.name, a.symbol, a.tf))
    return 0


if __name__ == "__main__":
    sys.exit(main())
