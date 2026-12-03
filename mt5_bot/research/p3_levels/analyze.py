# -*- coding: utf-8 -*-
"""From the cell accumulators to result tables (side-matched excess over arbitrary lines, week bootstrap)."""
from __future__ import annotations

import glob
import json
from pathlib import Path

import numpy as np
import pandas as pd

from research.p3_levels import census as Cn
from research.p3_levels import events as E
from research.p3_levels import levels as Lv
from research.p3_levels import stats as S

HALF_CI_STATS = ("bounce12", "bounce48", "signed12", "signed48")
TREND_NAMES = ("with", "against", "none")


def load_infos(workdir, part):
    infos = []
    for f in sorted(glob.glob(str(Path(workdir) / ("*_p%d.json" % part)))):
        infos.append(json.loads(Path(f).read_text(encoding="utf-8")))
    return infos


def build_scopes(infos):
    """[(scope, scope_id, tf, [cell stems])]: every cell, every (tf, group) pooled over tracks, every
    (tf, asset class) pooled over groups."""
    out = []
    by_g, by_c = {}, {}
    for i in infos:
        if i["n_instruments"] == 0:
            continue
        stem = "%s_%s_%s_p%d" % (i["tf"], i["track"], i["group"], i["part"])
        out.append(("cell", "cell:%s|%s|%s" % (i["tf"], i["track"], i["group"]), i["tf"], [stem]))
        by_g.setdefault((i["tf"], i["group"]), []).append(stem)
        by_c.setdefault((i["tf"], Cn.asset_class(i["group"])), []).append(stem)
    for (tf, g), st in sorted(by_g.items()):
        out.append(("group", "group:%s|%s" % (tf, g), tf, st))
    for (tf, c), st in sorted(by_c.items()):
        out.append(("class", "class:%s|%s" % (tf, c), tf, st))
    return out


def load_sum(workdir, stems, keys):
    tot = {}
    for s in stems:
        with np.load(Path(workdir) / (s + ".npz")) as z:
            for k in keys:
                tot[k] = z[k] if k not in tot else tot[k] + z[k]
    return tot


def _cols(prefix, d, i):
    return {prefix + k: float(v[i]) for k, v in d.items()}


def part1_rows(workdir, scope, sid, tf, stems, seed, names):
    """Rows (one per level type) of the main census for one scope."""
    z = load_sum(workdir, stems, ("w", "t", "counts"))
    W, Tt = z["w"], z["t"]
    n_types = len(names)
    res_all = S.boot_excess(W.sum(axis=3), seed)
    res_h = [S.boot_excess(W[:, :, :, h], seed + 1 + h) for h in (0, 1)]
    tot = W.sum(axis=(3, 4))                                  # (T, kind, side, 12)
    trend_m = [S.metrics(Tt.sum(axis=4)[:, :, :, c, :]) for c in range(3)]
    side_m = [S.metrics(tot[:, :, s:s + 1, :]) for s in range(2)]
    rows = []
    for ti in range(n_types):
        n_real, n_arb = tot[ti, 0, :, 0].sum(), tot[ti, 1, :, 0].sum()
        if n_real == 0:
            continue
        r = {"scope": scope, "scope_id": sid, "tf": tf, "type": names[ti], "family": Lv.type_family(names[ti]),
             "n_real": n_real, "n_arb": n_arb,
             "n_support": tot[ti, 0, 0, 0], "n_resistance": tot[ti, 0, 1, 0]}
        for k, (rl, ar, ex, lo, hi) in res_all.items():
            r.update({k + "_real": rl[ti], k + "_arb": ar[ti], k + "_ex": ex[ti], k + "_lo": lo[ti], k + "_hi": hi[ti]})
        for h in (0, 1):
            for k in HALF_CI_STATS:
                rl, ar, ex, lo, hi = res_h[h][k]
                r.update({"%s_ex_h%d" % (k, h): ex[ti], "%s_lo_h%d" % (k, h): lo[ti], "%s_hi_h%d" % (k, h): hi[ti]})
            r["n_real_h%d" % h] = W[ti, 0, :, h, :, 0].sum()
        for c, nm in enumerate(TREND_NAMES):
            r["n_trend_" + nm] = Tt[ti, 0, :, c, :, 0].sum()
            for k in ("bounce12", "bounce48", "signed12"):
                r["%s_ex_%s" % (k, nm)] = trend_m[c][k][2][ti]
        for s, nm in enumerate(("support", "resistance")):
            for k in ("bounce12", "bounce48"):
                r["%s_ex_%s" % (k, nm)] = side_m[s][k][2][ti]
        rows.append(r)
    return rows


def classify(df):
    """Reliably above / below the arbitrary lines: excess has the same sign in both halves and the 90%
    bootstrap interval of the whole-history excess excludes zero (separately for N=12 and N=48)."""
    for k in ("bounce12", "bounce48"):
        up = (df[k + "_ex_h0"] > 0) & (df[k + "_ex_h1"] > 0) & (df[k + "_lo"] > 0)
        dn = (df[k + "_ex_h0"] < 0) & (df[k + "_ex_h1"] < 0) & (df[k + "_hi"] < 0)
        df["verdict_" + k] = np.where(up, "above", np.where(dn, "below", "not different"))
        df["same_halves_" + k] = (np.sign(df[k + "_ex_h0"]) == np.sign(df[k + "_ex_h1"])) & df[k + "_ex_h0"].notna()
    return df


def zone_rows(workdir, scope, sid, tf, stems, seed, names):
    z = load_sum(workdir, stems, ("zw",))
    rows = []
    for zi, w in enumerate(E.ZONE_WIDTHS):
        W = z["zw"][zi]
        res = S.boot_excess(W.sum(axis=3), seed + 10 * zi, stats={k: S.MAIN_STATS[k] for k in ("bounce12", "bounce48")})
        resh = [S.boot_excess(W[:, :, :, h], seed + 10 * zi + 1 + h, stats={k: S.MAIN_STATS[k] for k in ("bounce12", "bounce48")})
                for h in (0, 1)]
        tot = W.sum(axis=(3, 4))
        for ti, nm in enumerate(names):
            n_real = tot[ti, 0, :, 0].sum()
            if n_real == 0:
                continue
            r = {"scope": scope, "scope_id": sid, "tf": tf, "type": nm, "half_width_A": w, "n_real": n_real,
                 "n_arb": tot[ti, 1, :, 0].sum()}
            for k, (rl, ar, ex, lo, hi) in res.items():
                r.update({k + "_real": rl[ti], k + "_arb": ar[ti], k + "_ex": ex[ti], k + "_lo": lo[ti], k + "_hi": hi[ti]})
                for h in (0, 1):
                    r["%s_ex_h%d" % (k, h)] = resh[h][k][2][ti]
            rows.append(r)
    return rows


def overshoot_rows(workdir, scope, sid, tf, stems, names):
    z = load_sum(workdir, stems, ("hist",))
    rows = []
    for ti, nm in enumerate(names):
        hr, ha = z["hist"][ti, 0], z["hist"][ti, 1]
        if hr.sum() == 0:
            continue
        o = S.overshoot_percentiles(hr, ha)
        r = {"scope": scope, "scope_id": sid, "tf": tf, "type": nm}
        for kind in ("real", "arb"):
            for k, v in o[kind].items():
                r["%s_%s" % (kind, k)] = v
        p90 = o["real"]["p90"]
        r["zone_half_width_90"] = next((str(w) for w in E.ZONE_WIDTHS if p90 <= w), ">0.5") if np.isfinite(p90) else ""
        rows.append(r)
    return rows


def vr_rows(workdir, scope, sid, tf, stems, seed, names):
    z = load_sum(workdir, stems, ("vw",))
    V = np.moveaxis(z["vw"], 2, 0)               # (split, T, kind, side, half, week, 7)
    tot_all = V.sum(axis=(4, 5))                  # (split, T, kind, side, 7)
    res = S.boot_p2(V.sum(axis=4), seed)
    half_did = [{k: dict(did=d["did"]) for k, d in _point_p2(V[:, :, :, :, h].sum(axis=4)).items()} for h in (0, 1)]
    rows = []
    for ti, nm in enumerate(names):
        if tot_all[0, ti, 0, :, 0].sum() == 0:
            continue
        for si, sp in enumerate(E.SPLITS):
            n_r = tot_all[si, ti, 0, :, :]
            n_a = tot_all[si, ti, 1, :, :]
            r = {"scope": scope, "scope_id": sid, "tf": tf, "type": nm, "split": sp,
                 "n_real": n_r[:, 0].sum(), "n_arb": n_a[:, 0].sum(),
                 "decided_bounce_real": n_r[:, 1].sum(), "decided_break_real": n_r[:, 2].sum(),
                 "decided_bounce_arb": n_a[:, 1].sum(), "decided_break_arb": n_a[:, 2].sum()}
            for k, d in res.items():
                for f in ("real", "arb", "excess", "did", "lo_ex", "hi_ex", "lo_did", "hi_did"):
                    r["%s_%s" % (k, f)] = d[f][si, ti]
                for h in (0, 1):
                    r["%s_did_h%d" % (k, h)] = half_did[h][k]["did"][si, ti]
            rows.append(r)
    return rows




def _point_p2(WK):
    """Point estimates only (no bootstrap) for a half: WK (split, T, kind, side, week, 7)."""
    out = {}
    for k, (r, a, e) in S.metrics(WK.sum(axis=4), S.P2_STATS).items():
        out[k] = dict(did=(r - r[:1]) - (a - a[:1]))
    return out
