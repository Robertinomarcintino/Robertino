# -*- coding: utf-8 -*-
"""One unit through the engine: indicators -> events -> warm-up discard -> kernel -> trades (mechanics M1 to M11).

``ChartData`` holds one instrument on one bar size, bar for bar: times, bid OHLC, tick volume, the effective spread per bar and the entry-hour test (``sp`` / ``ok``, loader rules of the earlier tracks:
research/p3_search2/conv.prep_unit), the round-trip commission in price units, and optionally the stress slippage per bar. ``data.chart_from_prepared`` builds it from the earlier tracks' prepared unit;
the tests build it by hand. Nothing here reads files.
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass, field

import numpy as np

from . import kernel as K
from . import signals as S
from . import structure as STR
from . import units as U
from . import zones as Z


@dataclass
class ChartData:
    symbol: str
    tf: str
    t: np.ndarray
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    sp: np.ndarray                 # effective spread per bar, price units (long entry pays it, short exit pays it)
    ok: np.ndarray                 # entry-hour spread test (D-035) per bar
    comm: float                    # round-trip commission, price units
    v: np.ndarray = None           # tick volume (indicators that use volume); None = no volume column (hand-made test data only; real data without it is an error, A3)
    track: str = "long"
    slip: np.ndarray = None        # stress slippage per bar in price units (None = not available)
    key: str = ""                  # cache key of the data (instrument / bar size / period)
    sp_c: np.ndarray = None        # C10: spread / entry-hour test / stress slippage evaluated at the TIME OF THE CLOSE of each bar (open time + bar length), for fills at a close; None = the values of the next
    ok_c: np.ndarray = None        # bar (the bar that opens at that time; hand-made test data only, real data always carries them: data.chart_from_prepared)
    slip_c: np.ndarray = None

    def __post_init__(self):
        n = len(self.t)
        for nm in ("o", "h", "l", "c", "sp", "ok"):
            if len(getattr(self, nm)) != n:
                raise ValueError("%s has %d values, t has %d" % (nm, len(getattr(self, nm)), n))
        if self.v is not None and len(self.v) != n:
            raise ValueError("v has %d values, t has %d" % (len(self.v), n))
        if not self.key:
            self.key = "%s|%s|%d|%d" % (self.symbol, self.tf, n, int(self.t[0]) if n else 0)

    def close_costs(self, stress: bool = False) -> tuple:
        """(spread, entry-hour test, slippage) at the close time of every bar (C10). The last bar takes its own values (it never gets an entry)."""
        def nxt(x, dt):
            x = np.asarray(x, dt)
            return np.concatenate([x[1:], x[-1:]]) if len(x) else x
        sp = np.asarray(self.sp_c, np.float64) if self.sp_c is not None else nxt(self.sp, np.float64)
        ok = np.asarray(self.ok_c, bool) if self.ok_c is not None else nxt(self.ok, bool)
        if stress:
            sl = np.asarray(self.slip_c, np.float64) if self.slip_c is not None else nxt(self.slip, np.float64)
        else:
            sl = None
        return sp, ok, sl

    def bars(self) -> dict:
        return {"t": np.asarray(self.t, np.int64), "o": np.asarray(self.o, np.float64), "h": np.asarray(self.h, np.float64), "l": np.asarray(self.l, np.float64),
                "c": np.asarray(self.c, np.float64), "v": None if self.v is None else np.asarray(self.v, np.float64)}


class VolumeMissing(ValueError):
    """A component's indicator uses volume but the chart data has none (A3: no silent zeros)."""


def indicator_uses_volume(short: str, params: dict) -> bool:
    """Whether an indicator's output depends on volume for these parameters, from research/p3_videoset_d/roles.py (its ``uses_volume`` entry): the default flag, switched off by the script's own
    ``no_volume`` parameter (alphatrend), and on for the volume-weighted average type 5 of cm_ultima (ma_type / ma_type2), which roles.py names in its note. Fixture indicators say it in a module
    attribute USES_VOLUME."""
    if short.startswith("fixture_"):
        return bool(getattr(_indicator_module(short), "USES_VOLUME", False))
    from research.p3_videoset_d import roles
    if short not in roles.ROLES:                    # not one of the 21 rebuilds (engine tests with their own compute function): the module import fails later if it does not exist
        return False
    entry = roles.ROLES[short]["uses_volume"]
    if short == "cm_ultima":
        return 5 in (int(params.get("ma_type", 1)), int(params.get("ma_type2", 1)))
    return bool(entry["default"]) and not bool(params.get("no_volume", False))


def _indicator_module(short: str):
    """ind_<short> of research/p3_videoset_d; fixtures ("fixture_..." names, engine tests only) live in this package."""
    pkg = "research.p3_exact" if short.startswith("fixture_") else "research.p3_videoset_d"
    return importlib.import_module("%s.ind_%s" % (pkg, short))


class IndicatorContext:
    """Chart-aligned indicator outputs by (component, key) for one unit. Components on the higher timeframe are computed on the higher bars and aligned by closed bars only (M11)."""

    def __init__(self, unit: U.Unit, chart: ChartData, htf: ChartData = None, cache: dict = None, compute=None):
        self.unit, self.chart, self.htf = unit, chart, htf
        self.cache = {} if cache is None else cache
        self._compute = compute            # optional override (name, bars, params) -> outputs, for tests
        if unit.htf is not None and htf is None and any(c.tf for c in unit.components):
            raise ValueError("unit %s needs higher-timeframe bars (%s)" % (unit.unit_id, unit.htf))

    def _raw(self, comp: U.Component, data: ChartData) -> dict:
        ck = (data.key, comp.indicator, comp.params_json)
        if ck not in self.cache:
            if data.v is None and indicator_uses_volume(comp.indicator, comp.params):
                raise VolumeMissing("component %r (%s) uses volume (roles.py) but the %s %s data has no tick volume" % (comp.name, comp.indicator, data.symbol, data.tf))
            bars = data.bars()
            if self._compute is not None:
                out = self._compute(comp.indicator, bars, comp.params)
            else:
                out = _indicator_module(comp.indicator).compute(bars, **comp.params)
            self.cache[ck] = out
        return self.cache[ck]

    def kind_of(self, comp: U.Component, key: str) -> str:
        if self._compute is not None:
            return getattr(self._compute, "kinds", {}).get(key, "value")
        return _indicator_module(comp.indicator).META["outputs"][key]["kind"]

    def get(self, comp_name: str, key: str) -> np.ndarray:
        comp = self.unit.component(comp_name)
        if comp.tf is None:
            raw = self._raw(comp, self.chart)
            if key not in raw:
                raise KeyError("indicator %s has no output %r" % (comp.indicator, key))
            return np.asarray(raw[key])
        raw = self._raw(comp, self.htf)
        if key not in raw:
            raise KeyError("indicator %s has no output %r" % (comp.indicator, key))
        step, cstep, mode = U.TF_SECONDS[comp.tf], U.TF_SECONDS[self.chart.tf], self.unit.htf_align
        if self.kind_of(comp, key) == "event":
            return S.align_htf_events(self.chart.t, self.htf.t, step, raw[key], cstep, mode)
        return S.align_htf_values(self.chart.t, self.htf.t, step, raw[key], cstep, mode)


def warmup_end(unit: U.Unit, chart: ChartData, htf: ChartData = None) -> int:
    """M9: the largest warm-up of the unit's components in chart bars (index of the last bar whose signals are discarded). A chart-timeframe component with W warm-up bars gives W; a higher-timeframe component
    gives the chart index of the first chart bar that carries the value of its bar number W, in the unit's htf_align setting (A2, signals.chart_index_of_htf_warmup). No component: 0 (nothing to discard)."""
    w = 0
    for c in unit.components:
        if c.tf is None:
            w = max(w, int(c.warmup))
        else:
            w = max(w, S.chart_index_of_htf_warmup(chart.t, htf.t, int(c.warmup), U.TF_SECONDS[c.tf], U.TF_SECONDS[chart.tf], unit.htf_align))
    return int(w)


@dataclass
class UnitRun:
    unit_id: str
    n_bars: int
    warmup_end: int
    trades: dict                                   # kernel arrays + t_entry, t_exit, zone, stop_a
    counts: dict                                   # everything the engine did not trade, by reason
    stress: bool = False
    extra: dict = field(default_factory=dict)


def simulate(chart: ChartData, long_ev, short_ev, exit_long, exit_short, *, exit_rule: dict, atr, stop_long=None, stop_short=None, target_long=None, target_short=None, warmup: int = -1,
             stress: bool = False, fill_at: str = "next_open", entry_mode: dict = None, xq_long=None, xq_short=None) -> tuple:
    """Pure core (no indicators): events -> warm-up discard -> kernel. Returns (trades dict, counts dict). ``warmup`` = warm-up end index: every event on a bar at or before it is discarded BEFORE the
    simulation (M9) and counted. exit_rule is the normalised exit rule of units.py."""
    n = len(chart.t)
    em = entry_mode or {"mode": "signal_close"}
    pbm = em["trigger"] if em.get("mode") == "pullback" else "none"            # Part P: close_back | touch | none
    lo, sh = np.asarray(long_ev, bool).copy(), np.asarray(short_ev, bool).copy()
    xl, xs = np.asarray(exit_long, bool).copy(), np.asarray(exit_short, bool).copy()
    w = min(int(warmup), n - 1) if n else 0
    cut = slice(0, w + 1) if warmup >= 0 else slice(0, 0)
    counts = {"entry_events_long": int(lo.sum()), "entry_events_short": int(sh.sum()), "discarded_by_warmup_long": int(lo[cut].sum()), "discarded_by_warmup_short": int(sh[cut].sum()),
              "discarded_by_warmup_own_exit": int(xl[cut].sum() + xs[cut].sum())}
    lo[cut] = False
    sh[cut] = False
    xl[cut] = False
    xs[cut] = False
    st, tg = exit_rule["stop"], exit_rule["target"]
    slip = None
    if stress:
        if chart.slip is None:
            raise ValueError("stress case needs ChartData.slip")
        slip = chart.slip
    spc, okc, slc = chart.close_costs(stress)
    tr = K.run(chart.o, chart.h, chart.l, chart.c, chart.sp, chart.ok, atr, lo, sh, xl, xs, slip=slip, fill_at=fill_at, sp_close=spc, ok_close=okc, slip_close=slc, comm=chart.comm, allow_long=exit_rule["sides"] in ("both", "long"),
               allow_short=exit_rule["sides"] in ("both", "short"), opposite_exits=exit_rule["opposite_exits"], stop_mode=st["mode"], stop_mult=first_stop_mult(st), trigger_r=float(st.get("trigger_r", 1.0)), target_r=float(tg.get("r", 0.0)), lock_r=float(st.get("lock_r", 0.0)), stop_long=stop_long,
               stop_short=stop_short, trail_as_is=bool(st.get("follow_as_is", False)), target_mode=tg["mode"], target_long=target_long, target_short=target_short, max_bars=exit_rule["max_bars"],
               xq_long=xq_long, xq_short=xq_short, pb_mode=pbm, pb_level=float(em.get("level", 0.5)), pb_wait=int(em.get("wait", 5)))
    counts.update(tr.pop("skips"))
    counts["trades_taken"] = int(len(tr["r"]))
    atr = np.asarray(atr, np.float64)
    t_all = np.asarray(chart.t, np.int64)
    step = U.TF_SECONDS[chart.tf]
    fc = fill_at == "signal_close"
    # time of the fill: the close time of the signal bar in signal_close mode (its trade index ``ie`` is the signal bar), the open of the entry bar otherwise
    touch = pbm == "touch"                          # a limit fill inside the candle: the fill time is taken as the OPEN time of that candle (the time of the touch inside it is unknown)
    tr["t_entry"] = t_all[tr["ie"]] + (step if fc and not touch else 0)
    close_exit = np.isin(tr["reason"], (K.R_XCC, K.R_OWNC, K.R_TIME, K.R_STRUCT)) if fc else np.zeros(len(tr["ix"]), bool)
    tr["t_exit"] = t_all[tr["ix"]] + np.where(close_exit, step, 0)
    tr["zone"] = Z.zone_of_times(tr["t_entry"], chart.track)
    with np.errstate(invalid="ignore", divide="ignore"):
        tr["stop_a"] = tr["dist"] / atr[(tr["ie"] - (1 if touch else 0)) if fc else tr["sig_i"]]       # signal_close: the ATR of the entry candle (the signal candle unless the entry mode is a pullback; touch: the candle before the entry candle, LEAD'S rule)
    if fc and touch:                                 # limit fill at the open or the level of the entry candle: the spread of that candle, no "next open" comparison
        tr["sp_cost"] = np.where(tr["side"] > 0, np.asarray(chart.sp)[tr["ie"]], np.where(close_exit, np.asarray(spc)[tr["ix"]], np.asarray(chart.sp)[tr["ix"]]))
        tr["next_open_worse_r"] = np.full(len(tr["ie"]), np.nan)
        tr["next_bar_not_at_close"] = np.full(len(tr["ie"]), np.nan)
    elif fc:
        sp_in = np.asarray(spc)[tr["ie"]]
        sp_out = np.where(close_exit, np.asarray(spc)[tr["ix"]], np.asarray(chart.sp)[tr["ix"]])
        tr["sp_cost"] = np.where(tr["side"] > 0, sp_in, sp_out)
        # C10d: how far the open of the next bar is from the fill close, in R, positive = the next open was worse for the trade; and whether the next bar opens at the close time
        nb = np.minimum(tr["ie"] + 1, len(t_all) - 1)
        raw = np.asarray(chart.o, np.float64)[nb] - np.asarray(chart.c, np.float64)[tr["ie"]]
        with np.errstate(invalid="ignore", divide="ignore"):
            tr["next_open_worse_r"] = -tr["side"] * raw / tr["dist"]
        tr["next_bar_not_at_close"] = (t_all[nb] != t_all[tr["ie"]] + step).astype(np.float64)
    else:
        tr["sp_cost"] = np.where(tr["side"] > 0, np.asarray(chart.sp)[tr["ie"]], np.asarray(chart.sp)[tr["ix"]])
        tr["next_open_worse_r"] = np.full(len(tr["ie"]), np.nan)
        tr["next_bar_not_at_close"] = np.full(len(tr["ie"]), np.nan)
    return tr, counts


def first_stop_atr_len(st: dict) -> int:
    """ATR length of the first stop: the ATR, break-even and trail_band (its ``init``) stops use one; an own level stop falls back to 14 (the ATR is then only written to the trade table)."""
    if st["mode"] == "trail_band":
        return int(st["init"]["atr_len"])
    return int(st.get("atr_len", 14))


def first_stop_mult(st: dict) -> float:
    if st["mode"] == "trail_band":
        return float(st["init"]["mult"])
    return float(st.get("mult", 1.5))


def atr_of(chart: ChartData, n: int) -> np.ndarray:
    """ATR(n) of the chart bars by research.p3_videoset_d.pine_ta.atr (M3), the value at the signal bar."""
    from research.p3_videoset_d import pine_ta
    return pine_ta.atr(np.asarray(chart.h, np.float64), np.asarray(chart.l, np.float64), np.asarray(chart.c, np.float64), int(n))


def _comp_sig(unit: U.Unit) -> list:
    return [[c.name, c.indicator, list(c.keys), c.params_json, c.tf] for c in unit.components] + [unit.htf, unit.htf_align]


class ChartCache(dict):
    """Round seven: the cache of one chart group. The indicator outputs and the ATR stay for the whole group (every unit reads them). The entry-event arrays ("ev") and the exit-event arrays ("xo") are
    cached per distinct spec, and in a pairs list every pair has its own, so they are kept only up to ``event_cap`` bytes, the least recently used going first. An evicted entry is computed again from the
    cached indicator outputs by the same code when a later unit asks for it: a result never depends on whether an entry was in the cache (tests/test_p3_exact_cache.py)."""
    EVENT_KINDS = ("ev", "xo")

    def __init__(self, event_cap: int = 256 * 1024 * 1024):
        super().__init__()
        self.event_cap = int(event_cap)
        self._order = {}                                   # key -> nbytes, in least recently used first order (dict order)
        self.event_bytes = 0
        self.evictions = 0

    @staticmethod
    def _size(v) -> int:
        return int(sum(getattr(x, "nbytes", 0) for x in v))

    def _tracked(self, k) -> bool:
        return isinstance(k, tuple) and len(k) > 1 and k[1] in self.EVENT_KINDS

    def __getitem__(self, k):
        v = super().__getitem__(k)
        if k in self._order:
            self._order[k] = self._order.pop(k)            # most recently used
        return v

    def __setitem__(self, k, v):
        super().__setitem__(k, v)
        if self._tracked(k):
            self.event_bytes -= self._order.pop(k, 0)
            nb = self._size(v)
            self._order[k] = nb
            self.event_bytes += nb
            while self.event_bytes > self.event_cap and len(self._order) > 1:
                old = next(iter(self._order))
                self.event_bytes -= self._order.pop(old)
                super().__delitem__(old)
                self.evictions += 1


def unit_events(unit: U.Unit, chart: ChartData, htf: ChartData = None, *, cache: dict = None, compute=None) -> dict:
    """Indicators -> entry events, own / state exit events, own stop and target levels, ATR and the warm-up end of one unit (everything before the kernel).
    G5: with a ``cache`` (a dict shared by the units of one chart) the ATR of each length, the entry events and the exit event arrays are computed ONCE per chart and shared by every unit that has the same
    entry / components / exit marks (the 45 frames of one entry share them). The arrays returned are shared: callers copy before they change them."""
    if chart.symbol != unit.instrument or chart.tf != unit.tf:
        raise ValueError("chart data %s %s is not the unit's %s %s" % (chart.symbol, chart.tf, unit.instrument, unit.tf))
    ctx = IndicatorContext(unit, chart, htf, cache, compute)
    ex = unit.exit
    n = len(chart.t)
    cs = U.canonical(_comp_sig(unit))
    ck = None if cache is None else (chart.key, "ev", U.canonical(unit.entry), cs)
    if ck is not None and ck in cache:
        lo, sh, both = cache[ck]
    else:
        lo, sh = S.eval_node(unit.entry, ctx)
        both = S.both_marks_candles(unit.entry, ctx)
        if ck is not None:
            cache[ck] = (lo, sh, both)
    xk = None if cache is None else (chart.key, "xo", U.canonical([ex["own_exits"], ex["state_exits"]]), cs)
    if xk is not None and xk in cache:
        xl, xs = cache[xk]
    else:
        xl, xs = np.zeros(n, bool), np.zeros(n, bool)
        for e in ex["own_exits"]:
            arr = S._bool(ctx.get(e["comp"], e["key"]))
            if e.get("unless_also"):                                 # optional (pair units): the mark does not count on a candle that carries the other mark of its indicator too
                arr = arr & ~S._bool(ctx.get(e["comp"], e["unless_also"]))
            if e["closes"] in ("long", "both"):
                xl |= arr
            if e["closes"] in ("short", "both"):
                xs |= arr
        for e in ex["state_exits"]:                                   # C8: not +1 (NaN included) closes a long, not -1 closes a short, at the next open
            s_ = np.asarray(ctx.get(e["comp"], e["key"]), np.float64)
            with np.errstate(invalid="ignore"):
                xl |= ~(s_ == 1.0)
                xs |= ~(s_ == -1.0)
        if xk is not None:
            cache[xk] = (xl, xs)
    st, tg = ex["stop"], ex["target"]
    stop_l = stop_s = tgt_l = tgt_s = None
    if st["mode"] in ("own_fixed", "own_trailing", "trail_band"):
        stop_l, stop_s = ctx.get(st["comp"], st["long_key"]), ctx.get(st["comp"], st["short_key"])
    if tg["mode"] == "own_fixed":
        tgt_l, tgt_s = ctx.get(tg["comp"], tg["long_key"]), ctx.get(tg["comp"], tg["short_key"])
    an = first_stop_atr_len(st)
    ak = None if cache is None else (chart.key, "atr", an)
    if ak is not None and ak in cache:
        atr = cache[ak]
    else:
        atr = atr_of(chart, an)
        if ak is not None:
            cache[ak] = atr
    xq_l = xq_s = None
    if "structure" in ex:                                             # Part S: chart-only, cached per chart and L
        qk = None if cache is None else (chart.key, "xq", int(ex["structure"]["L"]))
        if qk is not None and qk in cache:
            xq_l, xq_s = cache[qk]
        else:
            xq_l, xq_s = STR.exit_arrays(chart.l, chart.h, chart.c, int(ex["structure"]["L"]))
            if qk is not None:
                cache[qk] = (xq_l, xq_s)
    return {"lo": lo, "sh": sh, "xl": xl, "xs": xs, "stop_l": stop_l, "stop_s": stop_s, "tgt_l": tgt_l, "tgt_s": tgt_s, "atr": atr, "warmup": warmup_end(unit, chart, htf), "both_marks": both,
            "xq_l": xq_l, "xq_s": xq_s}


def run_unit(unit: U.Unit, chart: ChartData, htf: ChartData = None, *, stress: bool = False, cache: dict = None, compute=None) -> UnitRun:
    """The whole unit: components -> entry / exit events -> engine. ``cache`` (a dict) may be shared by units of the same instrument and bar size so that an indicator is computed once."""
    ev = unit_events(unit, chart, htf, cache=cache, compute=compute)
    tr, counts = simulate(chart, ev["lo"], ev["sh"], ev["xl"], ev["xs"], exit_rule=unit.exit, atr=ev["atr"], stop_long=ev["stop_l"], stop_short=ev["stop_s"], target_long=ev["tgt_l"],
                          target_short=ev["tgt_s"], warmup=ev["warmup"], stress=stress, fill_at=unit.fill_at, entry_mode=unit.entry_mode, xq_long=ev["xq_l"], xq_short=ev["xq_s"])
    return UnitRun(unit.unit_id, len(chart.t), ev["warmup"], tr, counts, stress, extra={"ev": ev})
