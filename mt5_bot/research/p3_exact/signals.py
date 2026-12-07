# -*- coding: utf-8 -*-
"""Entry / exit events from indicator outputs (PLAN section 11, brief section 3). Small pure functions on numpy arrays; no data access, no choice of which combinations are tested.

An EVENT array is boolean, True on the bar at whose close the event is known (the entry is at the open of the next bar). A STATE array is the lasting +1 / -1 / 0 (NaN = undefined). An event pair is
(long_events, short_events).

  flip_events(state)            long where the state becomes +1, short where it becomes -1; the first defined value is not an event
  mark_events(long, short)      Buy / Sell marks as they are (NaN = no mark)
  agree_within(a, b, k)         event of one at bar i counts when the other had an event in the same direction at bars i - k .. i; the entry bar is the later one (the bar i of the later event)
  gate_by_state(events, state)  long events kept only while the state (on the event bar) is +1, short events only while it is -1
  zone_events(...)              the event keys that research/p3_videoset_d/roles.py lists for a zone, picked by the labels the unit names (no new interpretation)
  align_htf_values / align_htf_events / chart_index_of_htf_warmup   higher-timeframe layer, only closed bars (M11, setting htf_align close | next_open) and the warm-up end in chart bars (M9, A2)
  eval_node(node, ctx)          the rule tree of a unit description (units.py) -> event pair
"""
from __future__ import annotations

import numpy as np

# ---------------------------------------------------------------------------------------------------------------------------------------------------- basic events


def _bool(x) -> np.ndarray:
    a = np.asarray(x)
    if a.dtype == np.bool_:
        return a.copy()
    a = a.astype(np.float64)
    with np.errstate(invalid="ignore"):
        return np.where(np.isnan(a), False, a != 0.0)


def flip_events(state) -> tuple:
    """A lasting state (+1 / -1 / 0) -> (long, short) events on the bar where it BECOMES +1 / -1. A bar is an event only when the previous bar has a defined value that differs (0 -> +1 and -1 -> +1
    count; the first defined value of the series does not, and neither does a bar that follows an undefined one)."""
    s = np.asarray(state, dtype=np.float64)
    n = len(s)
    lo = np.zeros(n, bool)
    sh = np.zeros(n, bool)
    if n > 1:
        prev, cur = s[:-1], s[1:]
        with np.errstate(invalid="ignore"):
            valid = np.isfinite(prev) & np.isfinite(cur) & (prev != cur)
            lo[1:] = valid & (cur == 1.0)
            sh[1:] = valid & (cur == -1.0)
    return lo, sh


def mark_events(long_mark, short_mark) -> tuple:
    """Buy / Sell marks as they are: True where the mark is true (non-zero); NaN is no mark; None = this side has no mark. At least one array is needed to know the length."""
    if long_mark is None and short_mark is None:
        raise ValueError("mark_events needs at least one array")
    n = len(long_mark if long_mark is not None else short_mark)
    lo = _bool(long_mark) if long_mark is not None else np.zeros(n, bool)
    sh = _bool(short_mark) if short_mark is not None else np.zeros(n, bool)
    return lo, sh


def _within(ev: np.ndarray, k: int) -> np.ndarray:
    """True at bar i when ev is True at some bar in i - k .. i."""
    n = len(ev)
    cs = np.concatenate([[0], np.cumsum(ev.astype(np.int64))])
    idx = np.arange(n)
    lo = np.maximum(idx - k, 0)
    return (cs[idx + 1] - cs[lo]) > 0


def agree_within(a, b, k: int) -> tuple:
    """a, b: event pairs. Per direction, an event of b counts when an event of a in the SAME direction happened on the same bar or within the k bars before it, and the other way round. The entry bar is
    the later one. (Literal reading: events are not used up; one event can pair with several events of the other indicator, each pairing that satisfies the rule gives an event on its later bar.)"""
    k = int(k)
    if k < 0:
        raise ValueError("k must be >= 0")
    out = []
    for da, db in zip(a, b):
        da, db = np.asarray(da, bool), np.asarray(db, bool)
        if len(da) != len(db):
            raise ValueError("event arrays differ in length")
        out.append((db & _within(da, k)) | (da & _within(db, k)))
    return out[0], out[1]


def gate_by_state(events, state) -> tuple:
    """Keep long events only while the state is +1 and short events only while it is -1 (state value on the event bar; NaN and 0 keep nothing)."""
    s = np.asarray(state, dtype=np.float64)
    lo, sh = events
    with np.errstate(invalid="ignore"):
        return np.asarray(lo, bool) & (s == 1.0), np.asarray(sh, bool) & (s == -1.0)


def combine_any(*pairs) -> tuple:
    """Union of event pairs (helper for tests and for units that list several keys of one mark kind)."""
    lo = np.zeros(len(pairs[0][0]), bool)
    sh = lo.copy()
    for a, b in pairs:
        lo |= np.asarray(a, bool)
        sh |= np.asarray(b, bool)
    return lo, sh


# ---------------------------------------------------------------------------------------------------------------------------------------------------- zone events
def _roles():
    from research.p3_videoset_d import roles
    return roles.ROLES


def zone_entries(short: str) -> list:
    """The zones of an indicator as roles.py lists them: [(index, name, type, events dict label -> key)]."""
    return [(i, z["name"], z["type"], dict(z["events"])) for i, z in enumerate(_roles()[short]["zone"])]


def zone_usable_as_entry(short: str, zone) -> bool:
    """A zone can be an entry only if roles.py lists at least one event key for it. ``zone`` = index or name."""
    return bool(_zone(short, zone)["events"])


def _zone(short: str, zone) -> dict:
    zs = _roles()[short]["zone"]
    if isinstance(zone, int):
        return zs[zone]
    m = [z for z in zs if z["name"] == zone]
    if len(m) != 1:
        raise KeyError("%s has no unique zone named %r" % (short, zone))
    return m[0]


def zone_event_keys(short: str, zone, long_label, short_label) -> tuple:
    """(long key, short key) of the labels the unit names, checked against roles.py. A label of None gives no event for that side. Raises where the zone has no event keys or a label is not listed."""
    z = _zone(short, zone)
    if not z["events"]:
        raise ValueError("zone %r of %s has no event keys in roles.py: it cannot be used as an entry" % (z["name"], short))
    keys = []
    for lab in (long_label, short_label):
        if lab is None:
            keys.append(None)
        elif lab not in z["events"]:
            raise KeyError("label %r is not an event of zone %r of %s (listed: %s)" % (lab, z["name"], short, sorted(z["events"])))
        else:
            keys.append(z["events"][lab])
    return keys[0], keys[1]


# ---------------------------------------------------------------------------------------------------------------------------------------------------- higher timeframe layer (M9, M11)
HTF_ALIGN = ("close", "next_open")


def _align_mode(mode) -> str:
    if mode not in HTF_ALIGN:
        raise ValueError("htf_align must be one of %s, not %r" % (HTF_ALIGN, mode))
    return mode


def _chart_stamp(t_chart, step_chart, mode) -> np.ndarray:
    """The chart-bar time that is compared with a higher bar's close time: the bar's CLOSE (open + chart step) for mode close, its OPEN for mode next_open."""
    t = np.asarray(t_chart, np.int64)
    if _align_mode(mode) == "close":
        if step_chart is None:
            raise ValueError("htf_align=close needs the chart step in seconds")
        return t + int(step_chart)
    return t


def htf_usable_index(t_chart, t_htf, step_htf: int, step_chart: int = None, mode: str = "close") -> np.ndarray:
    """Per chart bar: index of the last higher bar whose value the chart bar carries, -1 where none.
    close (default, A1): the chart bar carries a higher bar when the chart bar's CLOSE (open + chart step) is at or after the higher bar's close (open + higher step).
    next_open (the first build): the chart bar must OPEN at or after the higher bar's close."""
    stamp = _chart_stamp(t_chart, step_chart, mode)
    close = np.asarray(t_htf, np.int64) + int(step_htf)
    return np.searchsorted(close, stamp, side="right") - 1


def align_htf_values(t_chart, t_htf, step_htf: int, values, step_chart: int = None, mode: str = "close") -> np.ndarray:
    """Higher-timeframe series (line / state / value) on the chart bars: each chart bar sees the value of the last higher bar it carries (NaN before the first), see htf_usable_index. The value at chart
    bar i depends only on higher bars that are closed when chart bar i closes (close) or opens (next_open)."""
    v = np.asarray(values, np.float64)
    idx = htf_usable_index(t_chart, t_htf, step_htf, step_chart, mode)
    out = np.full(len(idx), np.nan)
    ok = idx >= 0
    out[ok] = v[idx[ok]]
    return out


def align_htf_events(t_chart, t_htf, step_htf: int, events, step_chart: int = None, mode: str = "close") -> np.ndarray:
    """Higher-timeframe events on the chart bars: the event of higher bar m is placed once, on the FIRST chart bar that carries bar m (close: chart close >= higher close; next_open: chart open >= higher
    close), and is not repeated."""
    stamp = _chart_stamp(t_chart, step_chart, mode)
    ev = np.asarray(events, bool)
    close = np.asarray(t_htf, np.int64)[ev] + int(step_htf)
    p = np.searchsorted(stamp, close, side="left")
    out = np.zeros(len(stamp), bool)
    out[p[p < len(stamp)]] = True
    return out


def chart_index_of_htf_warmup(t_chart, t_htf, warmup_bars_htf: int, step_htf: int = None, step_chart: int = None, mode: str = "close") -> int:
    """Warm-up end of a higher-timeframe component in chart bars (M9, A2): the chart index of the FIRST chart bar that carries the value of the higher bar with index ``warmup_bars_htf`` (same alignment as
    the values). Signals at or before it are discarded. If the higher series is shorter than that, or no chart bar carries it, every chart bar is warm-up (n)."""
    t_htf = np.asarray(t_htf, np.int64)
    w = int(warmup_bars_htf)
    if w >= len(t_htf):
        return len(t_chart)
    if step_htf is None:
        raise ValueError("step_htf is needed")
    stamp = _chart_stamp(t_chart, step_chart, mode)
    return int(np.searchsorted(stamp, t_htf[w] + int(step_htf), side="left"))


# ---------------------------------------------------------------------------------------------------------------------------------------------------- rule tree
class ArrayContext:
    """Chart-aligned arrays by (component name, key): ctx.get(comp, key). Used by the tests; the engine has its own context that computes the indicators."""

    def __init__(self, arrays: dict):
        self.arrays = dict(arrays)

    def get(self, comp: str, key: str) -> np.ndarray:
        return self.arrays[(comp, key)]


def eval_node(node: dict, ctx) -> tuple:
    """Evaluate a rule tree (plain dicts, see units.py) to (long_events, short_events).
      {"op": "flip",  "comp": c, "key": state_key}
      {"op": "marks", "comp": c, "long_key": k or None, "short_key": k or None}
      {"op": "zone",  "comp": c, "zone": index or name, "long_label": l or None, "short_label": l or None, "indicator": short name}
      {"op": "any",   "nodes": [node, node, ...]}      union of the event pairs (a long event of any, a short event of any)
      {"op": "agree", "a": node, "b": node, "k": int}
      {"op": "gate",  "events": node, "state": {"comp": c, "key": state_key}}"""
    op = node["op"]
    if op == "flip":
        return flip_events(ctx.get(node["comp"], node["key"]))
    if op == "marks":
        lk, sk = node.get("long_key"), node.get("short_key")
        return mark_events(ctx.get(node["comp"], lk) if lk else None, ctx.get(node["comp"], sk) if sk else None) if (lk or sk) else _raise("marks node without a key")
    if op == "zone":
        lk, sk = zone_event_keys(node["indicator"], node["zone"], node.get("long_label"), node.get("short_label"))
        return mark_events(ctx.get(node["comp"], lk) if lk else None, ctx.get(node["comp"], sk) if sk else None) if (lk or sk) else _raise("zone node without a label")
    if op == "any":
        return combine_any(*[eval_node(n, ctx) for n in node["nodes"]])
    if op == "agree":
        return agree_within(eval_node(node["a"], ctx), eval_node(node["b"], ctx), int(node["k"]))
    if op == "gate":
        st = node["state"]
        ev = eval_node(node["events"], ctx)
        if node.get("both_marks") == "none":                  # optional (pair units, the lead's reading): a candle that carries a long AND a short event is a candle with no event
            both = np.asarray(ev[0], bool) & np.asarray(ev[1], bool)
            ev = (np.asarray(ev[0], bool) & ~both, np.asarray(ev[1], bool) & ~both)
        return gate_by_state(ev, ctx.get(st["comp"], st["key"]))
    raise ValueError("unknown rule op %r" % (op,))


def both_marks_candles(node: dict, ctx):
    """Bool array of the candles that carry a long AND a short event of the events node of a ``gate`` node with both_marks = none (None for any other node)."""
    if node.get("op") != "gate" or node.get("both_marks") != "none":
        return None
    lo, sh = eval_node(node["events"], ctx)
    return np.asarray(lo, bool) & np.asarray(sh, bool)


def _raise(msg):
    raise ValueError(msg)


def node_components(node: dict) -> set:
    """Component names a rule tree refers to."""
    op = node["op"]
    if op in ("flip", "marks", "zone"):
        return {node["comp"]}
    if op == "any":
        return set().union(*[node_components(n) for n in node["nodes"]])
    if op == "agree":
        return node_components(node["a"]) | node_components(node["b"])
    if op == "gate":
        return node_components(node["events"]) | {node["state"]["comp"]}
    raise ValueError("unknown rule op %r" % (op,))
