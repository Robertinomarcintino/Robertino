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
    assert H.loader_rules_version() == "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"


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
    assert u0.attrs["price_rule"]["rule"] == "D-057+D-061" and u0.attrs["price_rule"]["bars_dropped"] > 0
    off = H.load_unit("IDX1", "D1", repo=repo, export=EXP, d057=False)
    assert off.attrs["price_rule"]["rule"] is None and off.attrs["price_rule"]["bars_dropped"] == 0
    for tf in ("D1", "H1", "H4"):
        u = H.load_unit("IDX1", tf, repo=repo, export=EXP)
        assert u.attrs["price_rule"]["rule"] == "D-057+D-061" and u.attrs["price_rule"]["flagged_bars"] == 1
        assert int(u["time"].min()) >= int(_days()[450]) + 86400
        v = H.load_unit("VIX", tf, repo=repo, export=EXP)
        assert v.attrs["price_rule"]["rule"] is None and v.attrs["price_rule"]["bars_dropped"] == 0
    assert H.loader_rules_version() == "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"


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


# ---------------------------------------------------------------- D-061 (programme v1.26)
K61 = 450


def _rev_series(k=K61, jump=0.15, back=1.0):
    """Close jumps by `jump` on bar k (open = previous close, so no gap: D-057 does not fire) and falls back by `back` of it on k+1."""
    o, c = _flat()
    c = c.copy()
    o = o.copy()
    base = c[k - 1]
    c[k] = base * (1 + jump)
    c[k + 1] = base * (1 + jump * (1 - back))
    o[k], o[k + 1] = base, c[k]
    c[k + 2:] = c[k + 2:] / c[k + 2] * c[k + 1] * 1.001
    o[k + 2:] = np.concatenate([[c[k + 1]], c[k + 2:-1]])
    return o, c


def _idx_build(tmp_path, monkeypatch, other_move=None, other_day=0, other_drop=(), names=("IDX1", "IDX2"), extra=None):
    """IDX1 has the reverting jump on day K61; IDX2 moves by other_move close to close on day K61 + other_day (None: no move).
    other_drop: day offsets for which IDX2 has no bar. extra: more {file: (symbol, group)} instruments, flat."""
    rows = {n: (n, "index", "long") for n in names}
    for f, (sy, gr) in (extra or {}).items():
        rows[f] = (sy, gr, "long")
    _universe(monkeypatch, rows)
    repo = tmp_path / "repo"
    t = _days()
    o, c = _rev_series()
    _w(repo, "D1", names[0], _frame(o, c, t), "bulk")
    _w(repo, "H1", names[0], _intraday(t[300:700], o[300:700], c[300:700], 3600, 24), "bulk")
    for n in names[1:] + tuple(extra or ()):
        o2, c2 = _flat(seed=5)
        if other_move is not None and n == names[1]:
            k = K61 + other_day
            f = (1 + other_move) * c2[k - 1] / c2[k]
            o2[k:] *= f
            c2[k:] *= f
        keep = np.ones(len(t), bool)
        for d in other_drop:
            keep[K61 + d] = False
        _w(repo, "D1", n, _frame(o2[keep], c2[keep], t[keep]), "bulk")
    H._STEP_CACHE.clear()
    H._IDX_CACHE.clear()
    return str(repo), t


def test_d061_pure_detector():
    o, c = _rev_series()
    assert list(PR.reverting_jump_bars(c)) == [K61]
    o, c = _rev_series(back=0.4)                   # reversed by less than half: not a candidate
    assert len(PR.reverting_jump_bars(c)) == 0
    o, c = _rev_series(back=0.5)                   # exactly half: candidate
    assert list(PR.reverting_jump_bars(c)) == [K61]
    o, c = _rev_series(jump=0.099)
    assert len(PR.reverting_jump_bars(c)) == 0
    o, c = _rev_series(jump=-0.15)                 # downward error
    assert list(PR.reverting_jump_bars(c)) == [K61]


def test_d061_caught_without_corroboration_all_timeframes(tmp_path, monkeypatch):
    repo, t = _idx_build(tmp_path, monkeypatch, other_move=None)
    for tf in ("D1", "H1", "H4"):
        u = H.load_unit("IDX1", tf, repo=repo, export=EXP)
        pr = u.attrs["price_rule"]
        assert pr["rule"] == "D-057+D-061" and pr["flagged_bars"] == 1 and pr["by_rule"].keys() == {"D-061"}
        assert int(u["time"].min()) >= int(t[K61]) + 86400
        assert pr["bars_dropped"] == len(H.load_unit("IDX1", tf, repo=repo, export=EXP, price_step_rules=False)) - len(u)
    off = H.load_unit("IDX1", "D1", repo=repo, export=EXP, d057=False)
    assert off.attrs["price_rule"]["bars_dropped"] == 0


@pytest.mark.parametrize("day", [0, -1, 1])
def test_d061_not_caught_with_other_index_move_on_day_before_after(tmp_path, monkeypatch, day):
    repo, t = _idx_build(tmp_path, monkeypatch, other_move=0.05 + 1e-4, other_day=day)
    u = H.load_unit("IDX1", "D1", repo=repo, export=EXP)
    assert u.attrs["price_rule"]["flagged_bars"] == 0 and u.attrs["price_rule"]["bars_dropped"] == 0
    # a move of the other index below 5% does not corroborate
    repo, t = _idx_build(tmp_path, monkeypatch, other_move=0.049, other_day=day)
    u = H.load_unit("IDX1", "D1", repo=repo, export=EXP)
    assert u.attrs["price_rule"]["flagged_bars"] == 1
    # a downward move of 5% or more corroborates too
    repo, t = _idx_build(tmp_path, monkeypatch, other_move=-0.06, other_day=day)
    assert H.load_unit("IDX1", "D1", repo=repo, export=EXP).attrs["price_rule"]["flagged_bars"] == 0


def test_d061_move_across_data_hole_does_not_corroborate_weekend_does(tmp_path, monkeypatch):
    # other index moves 8% on day +1 but its previous bar (day 0 and -1 missing) is 5 calendar days or more earlier: a hole, no corroboration
    repo, t = _idx_build(tmp_path, monkeypatch, other_move=0.08, other_day=1, other_drop=(-1, 0))
    gap = (t[K61 + 1] - t[K61 - 2]) / 86400
    assert gap > 4
    assert H.load_unit("IDX1", "D1", repo=repo, export=EXP).attrs["price_rule"]["flagged_bars"] == 1
    # the same move across a normal weekend (3 calendar days) corroborates: day 0 missing, the move lands on day +1 after a 1-2 day gap
    for k in range(K61 - 8, K61 + 8):                      # find a weekend step around the jump: a bar whose previous bar is 3 days earlier
        if (t[k] - t[k - 1]) // 86400 == 3:
            break
    assert (t[k] - t[k - 1]) // 86400 == 3
    rows = {n: (n, "index", "long") for n in ("IDX1", "IDX2")}
    _universe(monkeypatch, rows)
    o, c = _rev_series()
    _w(Path(repo).parent / "repo", "D1", "IDX1", _frame(o, c, t), "bulk")
    o2, c2 = _flat(seed=5)
    f = 1.08 * c2[k - 1] / c2[k]
    o2[k:] *= f
    c2[k:] *= f
    _w(Path(repo), "D1", "IDX2", _frame(o2, c2, t), "bulk")
    H._STEP_CACHE.clear()
    H._IDX_CACHE.clear()
    cor = dict((x[0], x) for x in H.index_corroboration(repo, EXP))["IDX2"]
    assert np.isfinite(cor[2][k]) and abs(cor[2][k] - 0.08) < 1e-9


def test_d061_usdx_ignored_both_ways(tmp_path, monkeypatch):
    repo, t = _idx_build(tmp_path, monkeypatch, other_move=None, names=("IDX1", "IDX2"), extra={"USDX": ("USDX", "index")})
    o, c = _rev_series()
    _w(Path(repo), "D1", "USDX", _frame(o, c, t), "bulk")
    H._STEP_CACHE.clear()
    H._IDX_CACHE.clear()
    assert H.price_rules_of("USDX") == []                                  # not judged
    assert H.load_unit("USDX", "D1", repo=repo, export=EXP).attrs["price_rule"]["bars_dropped"] == 0
    assert "USDX" not in [x[0] for x in H.index_corroboration(repo, EXP)]  # not used as corroboration
    assert H.load_unit("IDX1", "D1", repo=repo, export=EXP).attrs["price_rule"]["flagged_bars"] == 1


def test_d061_move_two_days_away_does_not_corroborate(tmp_path, monkeypatch):
    repo, t = _idx_build(tmp_path, monkeypatch, other_move=0.08, other_day=2)
    assert H.load_unit("IDX1", "D1", repo=repo, export=EXP).attrs["price_rule"]["flagged_bars"] == 1


def test_d061_other_without_bar_on_those_days_gives_no_corroboration(tmp_path, monkeypatch):
    # the other index moved 8% on the day, but its bar on that day is missing: nothing to corroborate with
    repo, t = _idx_build(tmp_path, monkeypatch, other_move=0.08, other_day=0, other_drop=(-1, 0, 1))
    assert H.load_unit("IDX1", "D1", repo=repo, export=EXP).attrs["price_rule"]["flagged_bars"] == 1


def test_d061_vix_exempt_and_not_usable_as_corroboration(tmp_path, monkeypatch):
    # VIX with the same reverting jump: exempt; and a big VIX move on the day does not corroborate the other index
    repo, t = _idx_build(tmp_path, monkeypatch, other_move=None, names=("IDX1", "IDX2"), extra={"VIX": ("VIX", "index")})
    o, c = _rev_series()
    _w(Path(repo), "D1", "VIX", _frame(o, c, t), "bulk")
    H._STEP_CACHE.clear()
    H._IDX_CACHE.clear()
    v = H.load_unit("VIX", "D1", repo=repo, export=EXP)
    assert v.attrs["price_rule"]["rule"] is None and v.attrs["price_rule"]["bars_dropped"] == 0
    u = H.load_unit("IDX1", "D1", repo=repo, export=EXP)
    assert u.attrs["price_rule"]["flagged_bars"] == 1                     # VIX moved 15% on the same day, not corroboration
    assert "VIX" not in [x[0] for x in H.index_corroboration(repo, EXP)]


def test_d061_non_index_instruments_untouched(tmp_path, monkeypatch):
    _universe(monkeypatch, {"CMD": ("CMD", "commodity", "long"), "FXX": ("FXX", "fx_major_minor", "long"), "ETF": ("ETF", "etf_us", "long"),
                            "IDX2": ("IDX2", "index", "long")})
    repo = tmp_path / "repo"
    t = _days()
    o, c = _rev_series()
    for n in ("CMD", "FXX", "ETF"):
        _w(repo, "D1", n, _frame(o, c, t), "bulk")
    o2, c2 = _flat(seed=5)
    _w(repo, "D1", "IDX2", _frame(o2, c2, t), "bulk")
    H._STEP_CACHE.clear()
    H._IDX_CACHE.clear()
    for n in ("CMD", "FXX", "ETF"):
        u = H.load_unit(n, "D1", repo=str(repo), export=EXP)
        assert "D-061" not in (u.attrs["price_rule"]["by_rule"] or {})
        assert "D-061" not in (u.attrs["price_rule"]["rule"] or "")
    assert H.price_rules_of("IDX2") == ["D-057", "D-061"]
    assert H.price_rules_of("CMD") == ["D-057"] and H.price_rules_of("ETF") == ["D-056"]
