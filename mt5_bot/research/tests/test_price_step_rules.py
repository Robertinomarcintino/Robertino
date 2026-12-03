# -*- coding: utf-8 -*-
"""Loader price-step rules D-056 / D-057 (programme v1.23 data note). Hand-made bars only (temporary directory)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
for p in (str(MT5), str(MT5 / "export")):
    if p not in sys.path:
        sys.path.insert(0, p)

import barsbin  # noqa: E402
from research.common import price_rules as PR  # noqa: E402
from research.p3_search import harness as H  # noqa: E402

EXP = "mt5bot_export"
PT = 1e-5
N = 700


def _ep(s):
    return int(pd.Timestamp(s).timestamp())


def _days(n=N, start="2010-01-04"):
    t = _ep(start) + 86400 * np.arange(n * 2)
    t = t[((t // 86400 + 3) % 7) < 5][:n]
    return t


def _flat(n=N, base=100.0, seed=2):
    """close, open with small ordinary moves (~0.5%)."""
    rng = np.random.default_rng(seed)
    c = base * np.exp(np.cumsum(rng.normal(0, 0.004, n)))
    o = np.concatenate([[base], c[:-1]]) * (1 + rng.normal(0, 0.001, n))
    return o, c


def _frame(o, c, t):
    h = np.maximum(o, c) * 1.002
    l = np.minimum(o, c) * 0.998
    return {"time": t, "open": o, "high": h, "low": l, "close": c, "tick_volume": np.full(len(t), 10, np.int64)}


def _step(o, c, k, ratio, open_ratio=None):
    """Price level multiplied by `ratio` from bar k on; the gap lands on the open of bar k (pure gap)."""
    o, c = o.copy(), c.copy()
    f = ratio * c[k - 1] / c[k]                  # close[k] / close[k-1] is exactly `ratio`
    o[k:] *= f
    c[k:] *= f
    return o, c


def test_d056_edges():
    o, c = _flat()
    k = 400
    for ratio, expect in ((0.5, True), (1 / 3, True), (2.0, True), (3.0, True), (1 / 10, True), (0.75, False), (2 / 3, False), (4 / 3, False), (3 / 2, False), (0.5 * 1.029, True), (0.5 * 1.031, False), (1 / 3 * 1.029, True), (1 / 3 * 1.031, False),
                          (0.5 * 0.971, True), (0.5 * 0.969, False), (0.8, False), (0.6, False), (1.5, False)):
        oo, cc = _step(o, c, k, ratio)
        got = k in PR.d056_bars(oo, cc)
        assert got == expect, (ratio, got)


def test_d056_forward_and_reverse_split_and_no_simple_ratio():
    o, c = _flat()
    assert 400 in PR.d056_bars(*_step(o, c, 400, 0.5))          # forward split 2:1
    assert 400 in PR.d056_bars(*_step(o, c, 400, 2.0))          # reverse split 1:2
    assert 400 in PR.d056_bars(*_step(o, c, 400, 5.0))          # reverse split 1:5 (relative open-to-close test)
    assert 400 not in PR.d056_bars(*_step(o, c, 400, 0.59))     # step at no simple ratio (EVRG-like)
    assert 400 not in PR.d056_bars(*_step(o, c, 400, 0.75))     # 3/4 and 2/3 are no longer split ratios (D-060)
    assert 400 not in PR.d056_bars(*_step(o, c, 400, 2 / 3))


def test_d056_pure_gap_edge():
    o, c = _flat()
    k = 400
    oo, cc = _step(o, c, k, 0.5)
    med = np.median(np.abs(cc / oo - 1)[k - 20:k])
    for mult, expect in ((2.9, True), (3.1, False)):
        o2, c2 = oo.copy(), cc.copy()
        c2[k] = o2[k] * (1 + mult * med)                    # own open-to-close move = mult x median
        # keep later closes consistent: shift the later bars so the step is not reversed
        c2[k + 1:] = cc[k + 1:] * (c2[k] / cc[k])
        o2[k + 1:] = oo[k + 1:] * (c2[k] / cc[k])
        assert (k in PR.d056_bars(o2, c2)) == expect, mult


def test_d056_reversal_edge_and_prior_bars():
    o, c = _flat()
    k = 400
    oo, cc = _step(o, c, k, 0.5)
    mv = cc[k] - cc[k - 1]
    for frac, expect in ((0.45, True), (0.55, False)):        # share of the move taken back at bar k+3
        c2 = cc.copy()
        c2[k + 3] = cc[k] - frac * mv
        assert (k in PR.d056_bars(oo, c2)) == expect, frac
    oo, cc = _step(o, c, 4, 0.5)                              # fewer than 5 bars before: not assessable
    assert 4 not in PR.d056_bars(oo, cc)


def test_d057_edges():
    o, c = _flat(base=100.0)
    k = 400

    def case(move, gin, rev, gout):
        oo, cc = o.copy(), c.copy()
        p = cc[k - 1]
        cc[k] = p * (1 + move)
        oo[k] = p + gin * (cc[k] - p)
        cc[k + 1] = cc[k] - rev * (cc[k] - p)
        oo[k + 1] = cc[k] + gout * (cc[k + 1] - cc[k])
        for a in (oo, cc):
            a[k + 2:] = a[k + 2:] * (cc[k + 1] / c[k + 1])
        oo[k + 2] = cc[k + 1]
        return PR.d057_bars(oo, cc)

    assert k in case(0.12, 0.9, 0.9, 0.9)
    assert k not in case(0.099, 0.9, 0.9, 0.9)          # move < 10%
    assert k in case(0.10001, 0.9, 0.9, 0.9)
    assert k not in case(0.12, 0.69, 0.9, 0.9)          # gap in < 70%
    assert k in case(0.12, 0.71, 0.9, 0.9)
    assert k not in case(0.12, 0.9, 0.49, 0.9)          # reversed by less than half
    assert k in case(0.12, 0.9, 0.51, 0.9)
    assert k not in case(0.12, 0.9, 0.9, 0.69)          # gap out < 70%
    assert k in case(0.12, 0.9, 0.9, 0.71)
    assert k not in case(-0.12 * 0 + 0.12, 0.0, 0.9, 0.9)  # intrabar crash: the move happens inside the bar


def test_d057_intrabar_crash_and_rebound_not_caught():
    o, c = _flat()
    k = 400
    oo, cc = o.copy(), c.copy()
    oo[k] = cc[k - 1]
    cc[k] = cc[k - 1] * 0.85                              # falls 15% during bar k, opens at the old close
    oo[k + 1] = cc[k]
    cc[k + 1] = cc[k] * 1.16                              # rebounds during bar k+1
    oo[k + 2:] *= cc[k + 1] / c[k + 1]
    cc[k + 2:] *= cc[k + 1] / c[k + 1]
    assert len(PR.d057_bars(oo, cc)) == 0


# ------------------------------------------------------------------------------------------ loader
def _w(repo, tf, name, arr, sub):
    p = Path(repo) / EXP / sub / "bars" / tf / (name + ".bars.gz")
    p.parent.mkdir(parents=True, exist_ok=True)
    barsbin.write_bars_bin(str(p), arr, PT, 5)


def _intraday(d1_t, o, c, step, per_day):
    """Intraday bars derived from the daily path: per_day bars per day, linear path, so a daily gap is also an intraday step."""
    t = []
    oo = []
    cc = []
    for i, d in enumerate(d1_t):
        a = np.linspace(o[i], c[i], per_day + 1)
        for j in range(per_day):
            t.append(d + j * step)
            oo.append(a[j])
            cc.append(a[j + 1])
    t = np.array(t, np.int64)
    oo = np.array(oo)
    cc = np.array(cc)
    h = np.maximum(oo, cc) * 1.0005
    l = np.minimum(oo, cc) * 0.9995
    return {"time": t, "open": oo, "high": h, "low": l, "close": cc, "tick_volume": np.full(len(t), 10, np.int64)}


def _build(tmp_path, name, steps, group_ok=True):
    """Instrument with D1, H1 and M15 files. steps = [(day index, ratio)]."""
    o, c = _flat()
    for k, r in steps:
        o, c = _step(o, c, k, r)
    t = _days()
    repo = tmp_path / "repo"
    _w(repo, "D1", name, _frame(o, c, t), "bulk")
    sl = slice(300, 700)                                     # intraday history only for the last 400 days
    _w(repo, "H1", name, _intraday(t[sl], o[sl], c[sl], 3600, 24), "bulk")
    _w(repo, "M15", name, _intraday(t[sl], o[sl], c[sl], 900, 96)[...] if False else _intraday(t[560:700], o[560:700], c[560:700], 900, 96), "local")
    return str(repo), t


def _universe(monkeypatch, rows):
    """rows: {file_name: (symbol, group, track)}; the loader looks groups and tracks up in universe tables."""
    g = pd.DataFrame([{"symbol": s, "file_name": f, "group": gr, "track": tr, "first_H1": "", "asset_class": "", "sub_class": "",
                       "affordable_H1": 1, "affordable_H4": 1, "affordable_D1": 1} for f, (s, gr, tr) in rows.items()])
    monkeypatch.setattr(H.C, "universe_table", lambda: g)
    from research.common import dataloader as dl
    tr = {f: t for f, (s, gr, t) in rows.items()}
    monkeypatch.setattr(dl, "track_of", lambda name, tracks_csv=None: tr.get(name, "none"))
    H._STEP_CACHE.clear()


@pytest.fixture()
def share(tmp_path, monkeypatch):
    _universe(monkeypatch, {"SHX.US": ("SHX.US", "share_us", "long")})
    return tmp_path


def test_loader_d056_start_applied_to_all_timeframes(share):
    repo, t = _build(share, "SHX.US", [(380, 0.5), (500, 1 / 3)])          # two steps: the last one counts
    last_day = int(t[500])
    for tf in ("D1", "H1", "H4", "M15"):
        u = H.load_unit("SHX.US", tf, repo=repo, export=EXP, price_step_rules=True) if tf != "M15" else H.load_unit("SHX.US", tf, repo=repo, export=EXP, m15_history_rule=False)
        a = H.load_unit("SHX.US", tf, repo=repo, export=EXP, price_step_rules=False, **({"m15_history_rule": False} if tf == "M15" else {}))
        pr = u.attrs["price_rule"]
        assert pr["rule"] == "D-056" and pr["flagged_bars"] == 2 and pr["last_flagged_day"] == str(pd.Timestamp(last_day, unit="s").date())
        assert int(u["time"].min()) >= last_day + 86400
        assert pr["bars_dropped"] == len(a) - len(u)
        # nothing altered: kept rows equal the old frame's rows after the cut
        exp = a[a["time"] >= last_day + 86400].reset_index(drop=True)
        pd.testing.assert_frame_equal(u, exp, check_exact=True)
    assert H.loader_rules_version() == "loader rules v3: D-034, D-035, M15, D-046, D-056, D-057"


def test_loader_unflagged_instrument_identical_and_switch_off(share):
    repo, t = _build(share, "SHX.US", [(500, 0.8)])                       # ratio 0.8: no simple ratio
    for tf in ("D1", "H1", "H4"):
        on = H.load_unit("SHX.US", tf, repo=repo, export=EXP)
        off = H.load_unit("SHX.US", tf, repo=repo, export=EXP, price_step_rules=False)
        old = H._load_unit_core("SHX.US", tf, repo, EXP)
        old = H.apply_broken_bar_rule(old, "SHX.US", tf)
        pd.testing.assert_frame_equal(on, old, check_exact=True)
        assert on.to_numpy().tobytes() == old.to_numpy().tobytes() == off.to_numpy().tobytes()
        assert on.attrs["price_rule"]["flagged_bars"] == 0 and on.attrs["price_rule"]["bars_dropped"] == 0


def test_loader_d057_start_all_timeframes_and_vix_exempt(tmp_path, monkeypatch):
    _universe(monkeypatch, {"IDX1": ("IDX1", "index", "long"), "VIX": ("VIX", "index", "long")})
    for name in ("IDX1", "VIX"):
        o, c = _flat()
        k = 450
        o[k] = c[k - 1] * 1.0
        # bar k: gap up 15% at the open and back down at the next open (price-level error)
        o[k], c[k] = c[k - 1] * 1.15, c[k - 1] * 1.15
        o[k + 1] = c[k - 1] * 1.0
        c[k + 1] = c[k - 1] * 1.0 * (1 + 0.001)
        t = _days()
        repo = tmp_path / "repo"
        _w(repo, "D1", name, _frame(o, c, t), "bulk")
        sl = slice(300, 700)
        _w(repo, "H1", name, _intraday(t[sl], o[sl], c[sl], 3600, 24), "bulk")
    H._STEP_CACHE.clear()
    repo = str(tmp_path / "repo")
    assert len(PR.d057_bars(o, c)) == 1
    # D-060: D-057 is on by default; d057=False switches it off
    u0 = H.load_unit("IDX1", "D1", repo=repo, export=EXP)
    assert u0.attrs["price_rule"]["rule"] == "D-057" and u0.attrs["price_rule"]["bars_dropped"] > 0
    off = H.load_unit("IDX1", "D1", repo=repo, export=EXP, d057=False)
    assert off.attrs["price_rule"]["rule"] is None and off.attrs["price_rule"]["bars_dropped"] == 0
    for tf in ("D1", "H1", "H4"):
        u = H.load_unit("IDX1", tf, repo=repo, export=EXP)
        assert u.attrs["price_rule"]["rule"] == "D-057" and u.attrs["price_rule"]["flagged_bars"] == 1
        assert int(u["time"].min()) >= int(_days()[450]) + 86400
        v = H.load_unit("VIX", tf, repo=repo, export=EXP)
        assert v.attrs["price_rule"]["rule"] is None and v.attrs["price_rule"]["bars_dropped"] == 0
    assert H.loader_rules_version() == "loader rules v3: D-034, D-035, M15, D-046, D-056, D-057"


def test_loader_without_d1_file_unchanged_and_listed(share):
    repo, t = _build(share, "SHX.US", [(500, 0.5)])
    p = Path(repo) / EXP / "bulk/bars/D1/SHX.US.bars.gz"
    p.unlink()
    H._STEP_CACHE.clear()
    u = H.load_unit("SHX.US", "H1", repo=repo, export=EXP)
    off = H.load_unit("SHX.US", "H1", repo=repo, export=EXP, price_step_rules=False)
    pd.testing.assert_frame_equal(u, off, check_exact=True)
    assert u.attrs["price_rule"]["d1_missing"] is True and u.attrs["price_rule"]["bars_dropped"] == 0


def test_loader_never_returns_data_after_discovery_end(share):
    repo, t = _build(share, "SHX.US", [(500, 0.5)])
    from research.common import dataloader as dl
    for tf in ("D1", "H1"):
        assert int(H.load_unit("SHX.US", tf, repo=repo, export=EXP)["time"].max()) < dl.DISCOVERY_END
