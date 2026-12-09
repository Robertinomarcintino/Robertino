# -*- coding: utf-8 -*-
"""Audit part 1 (research/p3_exact_audit/audit_part1_candles.py) on small synthetic charts: the standard unit keeps its 17 rows, a pullback close_back entry is checked against the ENTRY candle, an F30 stop with 3.0 x ATR,
an r-multiple target, a break-even stop, a structure exit at a close, and the rows that count what is not checked. The script is run as the audit runs it (command line, trades file, list file); only the candle loader is replaced by
a synthetic chart. Each failure case changes ONE stored number of a correct trade and expects exactly the row that owns that number to fail."""
import gzip
import json
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import data as DATA  # noqa: E402

SCRIPT = MT5 / "research" / "p3_exact_audit" / "audit_part1_candles.py"
DAY = 86400
N = 90
LEGACY_ROWS = 17


def wilder(h, l, c, n=14):
    tr = np.empty(len(h))
    tr[0] = h[0] - l[0]
    tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])))
    a = np.full(len(h), np.nan)
    a[n - 1] = tr[:n].mean()
    for i in range(n, len(h)):
        a[i] = (a[i - 1] * (n - 1) + tr[i]) / n
    return a


def flat_chart():
    """A flat chart (open = close = 100, high 100.5, low 99.5, spread 0.02): no stop of 1.5 x ATR is ever reached by itself."""
    t = 1_000_000_000 + np.arange(N, dtype=np.int64) * DAY
    o, c = np.full(N, 100.0), np.full(N, 100.0)
    h, l = np.full(N, 100.5), np.full(N, 99.5)
    sp = np.full(N, 0.02)
    return t, o, h, l, c, sp


def candle(ch, i, o, h, l, c):
    t, O, H, L, C, sp = ch
    O[i], H[i], L[i], C[i] = o, h, l, c


def unit(uid, stop=None, target=None, em=None, opp=True, structure=None, frame=None):
    ex = {"max_bars": 0, "opposite_exits": opp, "own_exits": [], "sides": "both", "state_exits": [], "stop": stop or {"atr_len": 14, "mode": "atr", "mult": 1.5}, "target": target or {"mode": "none"}}
    if structure:
        ex["structure"] = {"L": structure}
    u = {"unit_id": uid, "tf": "D1", "instrument": "SYN", "exit": ex}
    if em:
        u["entry_mode"] = em
    if frame:
        u["frame"] = frame
    return u


def trade(ch, uid, k, j, x, side, dist, reason, px=None, fill=None):
    """A correct stored trade: signal candle k, entry at the close of candle j, exit candle x (an exit at a close: the candle that closes then; otherwise the candle the stop or target is in). Prices of a
    buy: fill = close + spread of the next candle; of a sell: fill = close."""
    t, o, h, l, c, sp = ch
    if fill is None:
        fill = c[j] + sp[j + 1] if side > 0 else c[j]
    at_close = reason in ("opposite_signal_at_close", "own_exit_at_close", "structure_exit_at_close")
    if px is None:
        px = (c[x] if side > 0 else c[x] + sp[x + 1]) if at_close else None
    t_exit = int(t[x]) + DAY if at_close else int(t[x])
    r = side * (px - fill) / dist
    return {"unit_id": uid, "t_signal": int(t[k]), "t_entry": int(t[j]) + DAY, "t_exit": t_exit, "side": side, "fill": fill, "exit_price": px, "stop_distance": dist, "r_before_commission": r,
            "r_after_commission": r, "exit_reason": reason, "zone": 1}


def run_part1(tmp_path, ch, units, trades, monkeypatch):
    tdir = tmp_path / "run" / "tables"
    tdir.mkdir(parents=True)
    f = tdir / "trades_all_units.csv.gz"
    with gzip.open(f, "wt") as fh:
        fh.write("# run P3-9999 | synthetic\n")
        pd.DataFrame(trades).to_csv(fh, index=False)
    lst = tmp_path / "list.json"
    lst.write_text(json.dumps({"units": units}), encoding="utf-8")
    out = tmp_path / "out.csv"
    t, o, h, l, c, sp = ch
    monkeypatch.setattr(DATA, "prepare", lambda sym, tf, *a, **k: SimpleNamespace(t=t, o=o, h=h, l=l, c=c, sp=sp))
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), str(tmp_path / "run"), str(lst), str(out)])
    runpy.run_path(str(SCRIPT), run_name="__main__")
    d = pd.read_csv(out)
    return d


def sub(tmp_path, name):
    p = tmp_path / name
    p.mkdir()
    return p


def row(d, start):
    m = d[d["check"].str.startswith(start)]
    assert len(m) == 1, (start, list(d["check"]))
    r = m.iloc[0]
    return int(r["trades_checked"]), int(r["not_as_expected"])


def bad_rows(d):
    return sorted(d.loc[d["not_as_expected"] > 0, "check"])


# ---------------------------------------------------------------- the old standard unit
def test_old_standard_unit_keeps_its_rows_and_columns(tmp_path, monkeypatch):
    ch = flat_chart()
    t, o, h, l, c, sp = ch
    atr = wilder(h, l, c)
    uid = "S1|SYN|D1"
    d1 = 1.5 * atr[30]
    d2 = 1.5 * atr[50]
    buy = trade(ch, uid, 30, 30, 36, 1, d1, "opposite_signal_at_close")
    sell = trade(ch, uid, 50, 50, 56, -1, d2, "opposite_signal_at_close")
    # a buy stopped inside candle 63: low below the stop, the candle opens above it
    fill = c[60] + sp[61]
    d3 = 1.5 * atr[60]
    l[63] = fill - d3 - 0.2
    stp = trade(ch, uid, 60, 60, 63, 1, d3, "stop", px=fill - d3)
    d = run_part1(tmp_path, ch, [unit(uid)], [buy, sell, stp], monkeypatch)
    assert len(d) == LEGACY_ROWS and list(d.columns) == ["check", "trades_checked", "not_as_expected"]
    assert bad_rows(d) == []
    assert row(d, "entry time = close of the signal candle") == (3, 0)
    assert row(d, "stop distance = 1.5 x ATR(14) of the signal candle") == (3, 0)
    assert row(d, "buy, stop:") == (1, 0)
    assert not any(x.startswith(("pullback", "frames", "NOT CHECKED")) for x in d["check"])


def test_old_standard_unit_still_fails_where_it_should(tmp_path, monkeypatch):
    ch = flat_chart()
    t, o, h, l, c, sp = ch
    atr = wilder(h, l, c)
    uid = "S1|SYN|D1"
    bad = trade(ch, uid, 30, 30, 36, 1, 1.5 * atr[30] + 0.01, "opposite_signal_at_close")        # a stop distance that is not 1.5 x ATR
    d = run_part1(tmp_path, ch, [unit(uid)], [bad], monkeypatch)
    assert row(d, "stop distance = 1.5 x ATR(14) of the signal candle") == (1, 1)


# ---------------------------------------------------------------- pullback close_back
EM = {"mode": "pullback", "trigger": "close_back", "level": 0.5, "wait": 5}


def pb_chart():
    ch = flat_chart()
    # buy: signal candle 30 (high 101, low 99: level 100); candle 31 touches the level (low 99.8) and closes below it, with a very deep low (the candle before the entry candle: not part of the stop test);
    # candle 32 does not touch (low 100.1) and closes at 100.4, above the level: entry at its close
    candle(ch, 30, 99.2, 101.0, 99.0, 100.8)
    candle(ch, 31, 100.5, 100.8, 95.0, 99.9)
    candle(ch, 32, 99.9, 100.9, 100.1, 100.4)
    # sell: signal candle 50 (level 100); candle 51 touches (ask high 100.18 + 0.02) and closes above; candle 52 does not touch and closes at 99.6 below the level: entry at its close
    candle(ch, 50, 100.8, 101.0, 99.0, 99.2)
    candle(ch, 51, 99.5, 100.18, 99.4, 100.1)
    candle(ch, 52, 100.1, 99.9, 99.4, 99.6)
    ch[2][52] = 99.95
    return ch


def pb_trades(ch, uid):
    t, o, h, l, c, sp = ch
    atr = wilder(h, l, c)
    buy = trade(ch, uid, 30, 32, 36, 1, 1.5 * atr[32], "opposite_signal_at_close")
    sell = trade(ch, uid, 50, 52, 56, -1, 1.5 * atr[52], "opposite_signal_at_close")
    return buy, sell, atr


def test_pullback_close_back_buy_and_sell_are_checked_against_the_entry_candle(tmp_path, monkeypatch):
    ch = pb_chart()
    uid = "S2|SYN|D1"
    buy, sell, atr = pb_trades(ch, uid)
    d = run_part1(tmp_path, ch, [unit(uid, em=EM)], [buy, sell], monkeypatch)
    assert bad_rows(d) == [], d[d["not_as_expected"] > 0]
    assert row(d, "entry time = close of the signal candle") == (0, 0)             # an entry at the close of the signal candle is not what this unit does
    assert row(d, "pullback close_back: entry time is the close time") == (2, 0)
    assert row(d, "pullback close_back: entry candle is after the signal candle") == (2, 0)
    assert row(d, "pullback close_back: sell filled at the close of the entry candle") == (1, 0)
    assert row(d, "pullback close_back: buy filled at the close of the entry candle plus") == (1, 0)
    assert row(d, "pullback close_back: the level was touched") == (2, 0)
    assert row(d, "pullback close_back: entry candle closes on the right side") == (2, 0)
    assert row(d, "frames: stop distance =") == (2, 0)                                # 1.5 x ATR of the entry candle
    assert row(d, "frames: first stop: no earlier candle") == (2, 0)                  # candle 31 (low 95) lies between the signal candle and the entry candle: not part of the test
    # the signal candle's ATR is not the stop distance of a pullback trade
    assert abs(atr[30] - atr[32]) > 1e-6
    wrong = dict(buy, stop_distance=1.5 * atr[30])
    wrong["r_before_commission"] = (buy["exit_price"] - buy["fill"]) / wrong["stop_distance"]
    d = run_part1(sub(tmp_path, "w"), ch, [unit(uid, em=EM)], [wrong, sell], monkeypatch)
    assert row(d, "frames: stop distance =") == (2, 1)


@pytest.mark.parametrize("what", ["entry_not_after_signal", "fill", "level_not_touched", "wrong_side"])
def test_pullback_close_back_failures_are_found_by_their_own_row(tmp_path, monkeypatch, what):
    ch = pb_chart()
    t, o, h, l, c, sp = ch
    uid = "S2|SYN|D1"
    buy, sell, atr = pb_trades(ch, uid)
    if what == "entry_not_after_signal":
        buy["t_entry"] = int(t[30]) + DAY                                            # the signal candle's own close
        expect = "pullback close_back: entry candle is after the signal candle"
    elif what == "fill":
        buy["fill"] += 0.05
        buy["r_before_commission"] = (buy["exit_price"] - buy["fill"]) / buy["stop_distance"]
        expect = "pullback close_back: buy filled at the close of the entry candle plus"
    elif what == "level_not_touched":
        l[31] = 100.3                                                                 # the wait never reaches the level 100
        candle(ch, 31, 100.5, 100.8, 100.3, 99.9)
        l[32] = 100.1
        expect = "pullback close_back: the level was touched"
        buy["stop_distance"] = 1.5 * wilder(h, l, c)[32]
        buy["r_before_commission"] = (buy["exit_price"] - buy["fill"]) / buy["stop_distance"]
    else:
        c[32] = 99.95                                                                 # closes below the level: no entry
        buy["fill"] = c[32] + sp[33]
        buy["stop_distance"] = 1.5 * wilder(h, l, c)[32]
        buy["r_before_commission"] = (buy["exit_price"] - buy["fill"]) / buy["stop_distance"]
        expect = "pullback close_back: entry candle closes on the right side"
    d = run_part1(tmp_path, ch, [unit(uid, em=EM)], [buy, sell], monkeypatch)
    assert any(x.startswith(expect) for x in bad_rows(d)), (bad_rows(d), expect)


# ---------------------------------------------------------------- the further frames at the close
def test_f30_stop_is_checked_with_its_own_multiplier(tmp_path, monkeypatch):
    ch = flat_chart()
    t, o, h, l, c, sp = ch
    atr = wilder(h, l, c)
    uid = "S3|SYN|D1"
    stop3 = {"atr_len": 14, "mode": "atr", "mult": 3.0}
    fill = c[30] + sp[31]
    dist = 3.0 * atr[30]
    l[34] = fill - dist - 0.3
    stp = trade(ch, uid, 30, 30, 34, 1, dist, "stop", px=fill - dist)
    d = run_part1(tmp_path, ch, [unit(uid, stop=stop3, frame="F30_OPP")], [stp], monkeypatch)
    assert bad_rows(d) == []
    assert row(d, "stop distance = 1.5 x ATR(14) of the signal candle (standard exit)") == (0, 0)      # not a standard unit
    assert row(d, "frames: stop distance =") == (1, 0)
    assert row(d, "frames: buy, first stop:") == (1, 0)
    assert row(d, "frames: first stop: no earlier candle") == (1, 0)
    # 1.5 x ATR stored for a 3.0 unit: found
    bad = dict(stp, stop_distance=1.5 * atr[30], r_before_commission=-1.0, exit_price=fill - 1.5 * atr[30])
    d = run_part1(sub(tmp_path, "b"), ch, [unit(uid, stop=stop3, frame="F30_OPP")], [bad], monkeypatch)
    assert row(d, "frames: stop distance =") == (1, 1)


def test_f30_an_earlier_candle_reaching_the_stop_is_found(tmp_path, monkeypatch):
    ch = flat_chart()
    t, o, h, l, c, sp = ch
    atr = wilder(h, l, c)
    uid = "S3|SYN|D1"
    stop3 = {"atr_len": 14, "mode": "atr", "mult": 3.0}
    fill = c[30] + sp[31]
    dist = 3.0 * atr[30]
    l[32] = fill - dist - 0.5                                                     # candle 32 already reaches the stop, the trade claims candle 34
    l[34] = fill - dist - 0.3
    stp = trade(ch, uid, 30, 30, 34, 1, dist, "stop", px=fill - dist)
    d = run_part1(tmp_path, ch, [unit(uid, stop=stop3, frame="F30_OPP")], [stp], monkeypatch)
    assert row(d, "frames: first stop: no earlier candle") == (1, 1)


def test_target_exit_buy_and_sell(tmp_path, monkeypatch):
    ch = flat_chart()
    t, o, h, l, c, sp = ch
    atr = wilder(h, l, c)
    uid = "S4|SYN|D1"
    tg = {"mode": "r_multiple", "r": 2.0}
    fill_b, d_b = c[30] + sp[31], 1.5 * atr[30]
    tb = fill_b + 2.0 * d_b
    h[36] = tb + 0.1
    atr = wilder(h, l, c)                                                         # candle 36 lies before the sell's signal candle: its range enters that ATR
    buy = trade(ch, uid, 30, 30, 36, 1, d_b, "target", px=tb)
    fill_s, d_s = c[50], 1.5 * atr[50]
    ts = fill_s - 2.0 * d_s
    l[56] = ts - 0.2
    sell = trade(ch, uid, 50, 50, 56, -1, d_s, "target", px=ts)
    d = run_part1(tmp_path, ch, [unit(uid, target=tg, frame="F15_T2")], [buy, sell], monkeypatch)
    assert bad_rows(d) == []
    assert row(d, "frames: target exit:") == (2, 0)
    assert row(d, "frames: target: no earlier candle") == (2, 0)
    # a target price that is not fill + 2 R
    off = dict(buy, exit_price=tb - 0.05)
    off["r_before_commission"] = (off["exit_price"] - off["fill"]) / off["stop_distance"]
    d = run_part1(sub(tmp_path, "o"), ch, [unit(uid, target=tg, frame="F15_T2")], [off, sell], monkeypatch)
    assert row(d, "frames: target exit:") == (2, 1)
    # an earlier candle that already reached the target
    h[34] = tb + 0.1
    d = run_part1(sub(tmp_path, "e"), ch, [unit(uid, target=tg, frame="F15_T2")], [buy, sell], monkeypatch)
    assert row(d, "frames: target: no earlier candle") == (2, 1)


def test_break_even_stop(tmp_path, monkeypatch):
    ch = flat_chart()
    t, o, h, l, c, sp = ch
    atr = wilder(h, l, c)
    uid = "S5|SYN|D1"
    stop = {"atr_len": 14, "mode": "breakeven", "mult": 1.5, "trigger_r": 1.0}
    fill, dist = c[30] + sp[31], 1.5 * atr[30]
    h[33] = fill + dist + 0.1                                                     # candle 33 reaches the trigger; the stop moves to the fill from candle 34
    l[36] = fill - 0.1
    be = trade(ch, uid, 30, 30, 36, 1, dist, "trailing_stop", px=fill)
    d = run_part1(tmp_path, ch, [unit(uid, stop=stop, frame="BE_OPP")], [be], monkeypatch)
    assert bad_rows(d) == []
    assert row(d, "frames: break-even stop hit") == (1, 0)
    assert row(d, "frames: break-even: a trade stopped at the break-even stop") == (1, 0)
    h[33] = 100.5                                                                 # no candle reached the trigger: a break-even exit is then not explained
    d = run_part1(sub(tmp_path, "n"), ch, [unit(uid, stop=stop, frame="BE_OPP")], [be], monkeypatch)
    assert row(d, "frames: break-even: a trade stopped at the break-even stop") == (1, 1)


def test_structure_exit_at_close_and_only_frames(tmp_path, monkeypatch):
    ch = flat_chart()
    t, o, h, l, c, sp = ch
    uid = "S6|SYN|D1"
    L = 2
    candle(ch, 40, 100.0, 100.5, 99.2, 100.0)                                       # a swing low at 40 (strictly below the two lows before and after), confirmed from candle 43 on
    candle(ch, 45, 100.0, 100.5, 99.0, 99.1)                                        # closes below it
    candle(ch, 60, 100.0, 100.8, 99.5, 100.0)                                       # a swing high at 60
    candle(ch, 65, 100.0, 101.0, 99.5, 100.9)                                       # closes above it
    atr = wilder(h, l, c)
    buy = trade(ch, uid, 30, 30, 45, 1, 1.5 * atr[30], "structure_exit_at_close")
    sell = trade(ch, uid, 50, 50, 65, -1, 1.5 * atr[50], "structure_exit_at_close")
    d = run_part1(tmp_path, ch, [unit(uid, structure=L, opp=False, frame="XS2_ONLY")], [buy, sell], monkeypatch)
    assert bad_rows(d) == [], d[d["not_as_expected"] > 0]
    assert row(d, "frames: buy, structure exit: exit price") == (1, 0)
    assert row(d, "frames: buy, structure exit: that candle's close is below") == (1, 0)
    assert row(d, "frames: sell, structure exit: exit price") == (1, 0)
    assert row(d, "frames: sell, structure exit: that candle's close is above") == (1, 0)
    assert row(d, "frames: structure exit on: no candle between") == (2, 0)
    assert row(d, "frames: units with the opposite-signal exit off") == (2, 0)
    # the close of the exit candle is not beyond the swing: not a structure exit
    c[45] = 99.5
    h2 = h.copy()
    buy2 = dict(buy, exit_price=c[45], r_before_commission=(c[45] - buy["fill"]) / buy["stop_distance"])
    d = run_part1(sub(tmp_path, "x"), ch, [unit(uid, structure=L, opp=False, frame="XS2_ONLY")], [buy2, sell], monkeypatch)
    assert row(d, "frames: buy, structure exit: that candle's close is below") == (1, 1)
    del h2
    # a trade that ends by an opposite signal in an ONLY unit
    opp = dict(sell, exit_reason="opposite_signal_at_close")
    c[45] = 99.1
    d = run_part1(sub(tmp_path, "y"), ch, [unit(uid, structure=L, opp=False, frame="XS2_ONLY")], [buy, opp], monkeypatch)
    assert row(d, "frames: units with the opposite-signal exit off") == (2, 1)


def test_what_is_not_checked_is_counted(tmp_path, monkeypatch):
    ch = flat_chart()
    t, o, h, l, c, sp = ch
    uid = "S7|SYN|D1"
    touch = {"mode": "pullback", "trigger": "touch", "level": 0.5, "wait": 5}
    # a touch unit: entry at the open time of candle 32, the entry rows do not apply; the trade is counted
    tr = {"unit_id": uid, "t_signal": int(t[30]), "t_entry": int(t[32]), "t_exit": int(t[36]) + DAY, "side": 1, "fill": 100.02, "exit_price": 100.0, "stop_distance": 1.5,
          "r_before_commission": -0.02 / 1.5, "r_after_commission": -0.02 / 1.5, "exit_reason": "opposite_signal_at_close", "zone": 1}
    own = {"unit_id": "S8|SYN|D1", "t_signal": int(t[30]), "t_entry": int(t[30]) + DAY, "t_exit": int(t[36]) + DAY, "side": 1, "fill": 100.02, "exit_price": 100.0, "stop_distance": 1.5,
           "r_before_commission": -0.02 / 1.5, "r_after_commission": -0.02 / 1.5, "exit_reason": "opposite_signal_at_close", "zone": 1}
    own_unit = unit("S8|SYN|D1", stop={"mode": "own_fixed"}, target={"mode": "own_fixed"})
    d = run_part1(tmp_path, ch, [unit(uid, em=touch), own_unit], [tr, own], monkeypatch)
    assert list(d.columns) == ["check", "trades_checked", "not_as_expected", "trades_not_checked_here"]
    nc = d[d["check"].str.startswith("NOT CHECKED HERE")].set_index("check")["trades_not_checked_here"]
    assert int(nc[[x for x in nc.index if "touch trigger" in x][0]]) == 1
    assert int(nc[[x for x in nc.index if "own stop or target levels" in x][0]]) == 1
    assert bad_rows(d) == []
