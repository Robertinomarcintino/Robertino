# -*- coding: utf-8 -*-
"""Part M (round five): level 'pairs' with the direction filter A on the next larger bar size (--htf-filter; M15 -> H1, H1 -> H4, H4 -> D1, the lead's values).
Engine part: hand-made H1 chart and H4 bars, stand-in indicator outputs, every number worked out by hand: the engine's higher-timeframe layer (unit.htf, component tf, htf_align close) is the alignment asked for.
List part: the list maker with stand-in warm-up."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import make_level as ML  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from test_p3_exact_make_level import no_twin  # noqa: E402
from test_p3_exact_pairs import spec_a, spec_b  # noqa: E402

T0 = 1_500_000_000 - (1_500_000_000 % 86400)          # a midnight
NH, N4 = 48, 12


def chart(tf, n, step, key):
    c = np.full(n, 100.0)
    return E.ChartData(symbol="TST", tf=tf, t=T0 + np.arange(n, dtype=np.int64) * step, o=c, h=c + 0.5, l=c - 0.5, c=c, sp=np.zeros(n), ok=np.ones(n, bool), comm=0.0, key=key)


H1 = chart("H1", NH, 3600, "h1")
H4 = chart("H4", N4, 14400, "h4")


def ev(n, *idx):
    a = np.zeros(n, bool)
    a[list(idx)] = True
    return a


def build(htf, warm_b=5, warm_a=2):
    d = ML.pair_unit_dict(spec_b(), spec_a(), "TST", "H1", {}, warm_b, {}, warm_a, htf)
    return U.Unit.from_dict(d)


def compute_of(b_marks, a_state_h4=None, a_state_h1=None):
    def comp(name, bars, params):
        if name == "b":
            return b_marks
        return {"st": a_state_h4 if len(bars["t"]) == N4 else a_state_h1}
    comp.kinds = {"buy": "event", "sell": "event", "st": "side"}
    return comp


def test_unit_carries_the_higher_size_in_its_rules_and_ids():
    u4, u1 = build("H4"), build(None)
    assert u4.htf == "H4" and u4.component("f").tf == "H4" and u4.component("a").tf is None and u1.htf is None and u1.component("f").tf is None
    assert u4.setup_id != u1.setup_id and u4.rules_hash != u1.rules_hash and u4.unit_id != u1.unit_id


def test_no_look_ahead_at_an_open_higher_candle_and_a_candle_closing_at_the_same_instant_counts():
    # H4 bar 0 = 00:00-04:00 (closes 04:00), bar 1 = 04:00-08:00 (closes 08:00), bar 2 closes 12:00. State of A: bar 0 = -1, bar 1 = +1, bar 2 = +1, then +1.
    st = np.ones(N4)
    st[0] = -1.0
    u = build("H4", warm_b=0, warm_a=0)
    ctx = E.IndicatorContext(u, H1, H4, {}, compute_of({"buy": ev(NH), "sell": ev(NH)}, a_state_h4=st))
    s = ctx.get("f", "st")
    # H1 bars 0..2 close at 01:00..03:00: bar 0 of H4 is not closed yet -> NaN. Bar 3 closes at 04:00 = the close of H4 bar 0: counts (-1). Bars 4, 5, 6 (close 05:00 .. 07:00): H4 bar 1 is still OPEN -> still bar 0's -1.
    # Bar 7 closes at 08:00 = the close of H4 bar 1: counts (+1).
    assert np.isnan(s[:3]).all() and s[3] == -1.0 and (s[3:7] == -1.0).all() and s[7] == 1.0 and (s[7:11] == 1.0).all()
    # the trade tests use bars after the ATR(14) of the chart is defined: H4 bar 3 closes 16:00, bar 4 closes 20:00 (= the close of H1 bar 19), bar 5 closes 24:00.
    # State: bar 3 = -1, bar 4 = +1. A buy at H1 bar 18 (closes 19:00, H4 bar 4 still OPEN) sees bar 3 = -1: blocked. A buy at bar 19 (closes 20:00, the same instant) sees bar 4 = +1: passes.
    st = np.ones(N4)
    st[3] = -1.0
    marks = {"buy": ev(NH, 18, 19), "sell": ev(NH)}
    ev_ = E.unit_events(u, H1, H4, compute=compute_of(marks, a_state_h4=st))
    assert np.flatnonzero(ev_["lo"]).tolist() == [19]
    r = E.run_unit(u, H1, H4, compute=compute_of(marks, a_state_h4=st))
    assert r.counts["trades_taken"] == 0 and r.counts["incomplete_open_at_data_end"] == 1           # the one trade (opened at the close of bar 19) is still open at the end of the data
    # mirrored state: bar 3 = +1, bar 4 = -1: the buy at 18 passes (the open candle must not be seen), the buy at 19 is blocked
    st2 = np.ones(N4)
    st2[4] = -1.0
    ev2 = E.unit_events(u, H1, H4, compute=compute_of(marks, a_state_h4=st2))
    assert np.flatnonzero(ev2["lo"]).tolist() == [18]


def entries(u, marks, **st):
    """Indices of the bars at which a trade opened: exit them by a far stop-free ending is not possible, so read the engine's own event array after the gate."""
    ev_ = E.unit_events(u, H1, H4, compute=compute_of(marks, **st))
    return np.flatnonzero(ev_["lo"]).tolist(), np.flatnonzero(ev_["sh"]).tolist(), ev_["warmup"]


def test_gate_events_by_hand_on_the_higher_bars():
    st = np.ones(N4)
    st[0] = -1.0
    u = build("H4", warm_b=0, warm_a=0)
    lo, sh, w = entries(u, {"buy": ev(NH, 5, 7, 20), "sell": ev(NH, 9)}, a_state_h4=st)
    assert lo == [7, 20] and sh == [] and w == 3                       # buy at 5 blocked (-1 seen), buy at 7 passes (+1 from 08:00), sell at 9 needs -1: blocked; warm-up 0 H4 bars -> chart bar 3 (first bar that carries H4 bar 0)


def test_warmup_is_the_later_of_b_and_the_chart_candle_that_first_carries_a_warmup_value():
    # A warm-up 2 H4 bars: the first chart bar that carries the value of H4 bar number 2 (closes 12:00) is H1 bar 11 (closes 12:00)
    assert E.warmup_end(build("H4", warm_b=5, warm_a=2), H1, H4) == 11
    assert E.warmup_end(build("H4", warm_b=20, warm_a=2), H1, H4) == 20          # B later than A
    assert E.warmup_end(build("H4", warm_b=0, warm_a=0), H1, H4) == 3             # H4 bar 0 closes at 04:00 = the close of H1 bar 3
    assert E.warmup_end(build("H4", warm_b=0, warm_a=11), H1, H4) == NH - 1        # H4 bar 11 closes at 48:00 = the close of the last H1 bar
    assert E.warmup_end(build("H4", warm_b=0, warm_a=12), H1, H4) == NH            # A never warms up inside the data: every chart bar is warm-up


def test_same_size_pair_and_higher_size_pair_differ():
    # B buy at H1 bar 5. A on H1: +1 everywhere (the buy passes). A on H4: bar 0 = -1, bar 1 = +1 (still open at bar 5's close) -> the buy is blocked.
    st4 = np.ones(N4)
    st4[0] = -1.0
    marks = {"buy": ev(NH, 5), "sell": ev(NH)}
    same = build(None, warm_b=0, warm_a=0)
    ev_same = E.unit_events(same, H1, None, compute=compute_of(marks, a_state_h1=np.ones(NH)))
    higher = build("H4", warm_b=0, warm_a=0)
    ev_high = E.unit_events(higher, H1, H4, compute=compute_of(marks, a_state_h4=st4))
    assert np.flatnonzero(ev_same["lo"]).tolist() == [5] and np.flatnonzero(ev_high["lo"]).tolist() == []


# ---------------------------------------------------------------------------------------------------------------------------------------------------- the list maker
class TWm:
    def __init__(self):
        self.calls = []

    def __call__(self, ind, params, minutes):
        self.calls.append((ind, minutes))
        return 100 + minutes // 15 if ind != "a" else 7 + minutes // 15


def test_list_maker_htf_filter_lists_only_charts_with_a_larger_size_that_is_affordable_with_history():
    charts = [("EURUSD", "M15"), ("EURUSD", "H1"), ("EURUSD", "H4"), ("EURUSD", "D1"), ("GBPUSD", "H1"), ("USDJPY", "H4")]
    tw = TWm()
    spec_pairs = dict(test_warmup=tw, same_as=no_twin, charts=charts, afford=lambda s, tf: not (s == "GBPUSD" and tf == "H4"), has_history=lambda s, tf: not (s == "USDJPY" and tf == "D1"))

    def make(htf):
        return ML.make_level("pairs", "A", "T-M", htf_filter=htf, **spec_pairs)
    res = make(True)
    h = json.loads(res["json_text"])
    assert h["htf_filter"] == {"M15": "H1", "H1": "H4", "H4": "D1"} and "htffilter_" in h["list_id"]
    assert sorted(set((u.instrument, u.tf, u.htf) for u in res["units"])) == [("EURUSD", "H1", "H4"), ("EURUSD", "H4", "D1"), ("EURUSD", "M15", "H1")]
    assert sorted(h["not_listed_htf_filter"]) == ["EURUSD D1 (no larger bar size)", "GBPUSD H1 (H4 not affordable)"] and h["not_listed_no_history"] == ["USDJPY H4"]
    assert ("EURUSD", "D1") not in res["charts"] and ("GBPUSD", "H1") not in res["charts"] and ("USDJPY", "H4") not in res["charts"]
    for u in res["units"]:
        assert u.component("f").tf == u.htf and u.component("a").tf is None and u.entry["op"] == "gate"
        # warm-up: B in chart bars of its own size, A in bars of the larger size (stand-in values depend on the minutes the call was made with)
        minutes = {"M15": 15, "H1": 60, "H4": 240, "D1": 1440}
        assert (u.component("f").indicator, minutes[u.htf]) in tw.calls and (u.component("a").indicator, minutes[u.tf]) in tw.calls
    # the same-size list is untouched by the option and has no unit id in common with the higher-size list
    base = make(False)
    assert "htf_filter" not in json.loads(base["json_text"]) and all(u.htf is None for u in base["units"])
    assert not {u.unit_id for u in base["units"]} & {u.unit_id for u in res["units"]}
    assert "Direction filter on the next larger bar size" in res["md_text"] and "Direction filter" not in base["md_text"]
    with pytest.raises(ML.MakeLevelError):
        ML.make_level("alone", "A", "T-M", htf_filter=True, **spec_pairs)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- the audit's own plain loops
def audit_fns():
    src = (MT5 / "research" / "p3_exact_audit" / "audit_part2_resim.py").read_text(encoding="utf-8")
    ns = {"np": np}
    exec(src[src.index("def fin(x):"):src.index("def near(")], ns)           # noqa: S102 - the audit's own functions
    return ns


def test_audit_alignment_warmup_and_gate_loops_agree_with_the_engine():
    A = audit_fns()
    r = np.random.default_rng(3)
    raw = r.choice([-1.0, 0.0, 1.0, np.nan], N4)
    mine = A["align_state"](H1.t.tolist(), 3600, H4.t.tolist(), 14400, raw.tolist())
    from research.p3_exact import signals as S
    eng = S.align_htf_values(H1.t, H4.t, 14400, raw, 3600, "close")
    assert np.array_equal(np.asarray(mine), eng, equal_nan=True)
    # a chart whose candles do not start on the larger grid (a gap in the data): still the same rule
    t_odd = np.concatenate([H1.t[:10], H1.t[14:]])
    mine = A["align_state"](t_odd.tolist(), 3600, H4.t.tolist(), 14400, raw.tolist())
    assert np.array_equal(np.asarray(mine), S.align_htf_values(t_odd, H4.t, 14400, raw, 3600, "close"), equal_nan=True)
    for wa in (0, 1, 2, 5, 11, 12, 20):
        for wb in (0, 4, 30):
            u = build("H4", warm_b=wb, warm_a=wa)
            own = A["own_warmup"]([(int(c.warmup), None if c.tf is None else 14400) for c in u.components], H1.t.tolist(), 3600, H4.t.tolist())
            assert own == E.warmup_end(u, H1, H4), (wa, wb)
    # gate: both marks on a candle are no mark; NaN and 0 states let nothing through
    st = np.array([1, 1, -1, -1, 0, np.nan] + [1] * 6, float)
    b_lo, b_sh = ev(NH, 5, 8, 9, 20, 30, 31), ev(NH, 8, 12, 20, 31)
    u = build("H4", warm_b=0, warm_a=0)
    e = E.unit_events(u, H1, H4, compute=compute_of({"buy": b_lo, "sell": b_sh}, a_state_h4=st))
    state = A["align_state"](H1.t.tolist(), 3600, H4.t.tolist(), 14400, st.tolist())
    lo, sh = A["gate_lists"](b_lo.tolist(), b_sh.tolist(), True, state)
    assert lo == e["lo"].tolist() and sh == e["sh"].tolist() and any(lo) and any(sh)
