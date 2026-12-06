# -*- coding: utf-8 -*-
"""Loader for the platform tool's plot output and for bar-history files. Tolerant by design: the exact JSON shape of the tool is not confirmed.

Accepted plot output (anywhere inside the JSON, found by a depth-first search):
  rows     [{"t": <unix s>, "plots": {plot_id: value, ...}}, ...]           (time key may also be "time" / "timestamp"; "plots" may also be "values" / "data")
  columns  {"t": [...], "plots": {plot_id: [...], ...}}                      (or plots as a list of lists: ids become "0", "1", ...)
Plot id -> title mapping, in this order of preference:
  1. the `titles` argument (dict id->title, or list of titles in plot order);
  2. found inside the JSON: a list of {"id": .., "title"|"name"|"plot_title"|"label": ..}, or a dict id -> "title" / id -> {"title": ..} (keys such as metainfo / plots / script / styles /
     inputs-of-script-info are all searched; the candidate covering most of the data's plot ids wins);
  3. otherwise the ids themselves are used as titles.
Time: seconds; if the median is above 1e11 it is taken as milliseconds and divided by 1000 (noted in `PlatformData.notes`).
Values: null / "NaN" / missing -> NaN; true / false -> 1.0 / 0.0.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

TKEYS = ("t", "time", "timestamp", "timestamps", "times")
PKEYS = ("plots", "values", "data", "series")
TITLE_KEYS = ("title", "name", "plot_title", "label", "plotTitle")
BAR_ALIASES = {"t": TKEYS, "o": ("o", "open"), "h": ("h", "high"), "l": ("l", "low"), "c": ("c", "close"), "v": ("v", "volume", "vol")}


@dataclass
class PlatformData:
    t: np.ndarray                                     # int64 unix seconds
    plots: dict                                       # title -> float64 array
    id_to_title: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)


def _load(obj):
    if isinstance(obj, (str, Path)):
        p = Path(obj)
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
        return json.loads(str(obj))
    return obj


def _num(v) -> float:
    if v is None:
        return float("nan")
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def _tkey(d: dict):
    for k in TKEYS:
        if k in d:
            return k
    return None


def _find_data(node, depth=0):
    """Return ('columns', t_list, {id: list}) or ('rows', [..], None) for the first matching node, else None."""
    if depth > 8:
        return None
    if isinstance(node, dict):
        tk = _tkey(node)
        if tk is not None and isinstance(node[tk], list):
            for pk in PKEYS:
                pv = node.get(pk)
                if isinstance(pv, dict) and pv and all(isinstance(x, list) for x in pv.values()):
                    return ("columns", node[tk], {str(k): v for k, v in pv.items()})
                if isinstance(pv, list) and pv and all(isinstance(x, list) for x in pv):
                    return ("columns", node[tk], {str(i): v for i, v in enumerate(pv)})
        for v in node.values():
            r = _find_data(v, depth + 1)
            if r is not None:
                return r
    elif isinstance(node, list):
        if node and all(isinstance(x, dict) and _tkey(x) is not None and any(isinstance(x.get(pk), (dict, list)) for pk in PKEYS) for x in node):
            return ("rows", node, None)
        for v in node:
            r = _find_data(v, depth + 1)
            if r is not None:
                return r
    return None


def _title_of(d):
    if isinstance(d, str):
        return d
    if isinstance(d, dict):
        for k in TITLE_KEYS:
            if isinstance(d.get(k), str):
                return d[k]
    return None


def _candidates(node, out, depth=0):
    if depth > 8:
        return
    if isinstance(node, dict):
        m = {}
        for k, v in node.items():
            t = _title_of(v)
            if t is not None and isinstance(k, str):
                m[k] = t
        if len(m) >= 1:
            out.append(m)
        for v in node.values():
            _candidates(v, out, depth + 1)
    elif isinstance(node, list):
        m = {}
        for x in node:
            if isinstance(x, dict) and "id" in x and _title_of(x) is not None and not isinstance(x.get("id"), (dict, list)):
                m[str(x["id"])] = _title_of(x)
        if m:
            out.append(m)
        for x in node:
            _candidates(x, out, depth + 1)


def load_platform_output(src, titles=None) -> PlatformData:
    obj = _load(src)
    found = _find_data(obj)
    if found is None:
        raise ValueError("no plot data found: expected rows [{t, plots:{..}}] or columns {t:[..], plots:{..:[..]}}")
    kind, a, b = found
    notes = []
    if kind == "rows":
        t_raw = [r[_tkey(r)] for r in a]
        ids = []
        for r in a:
            pv = next(r[pk] for pk in PKEYS if isinstance(r.get(pk), (dict, list)))
            keys = [str(k) for k in pv.keys()] if isinstance(pv, dict) else [str(i) for i in range(len(pv))]
            for k in keys:
                if k not in ids:
                    ids.append(k)
        cols = {k: np.full(len(a), np.nan) for k in ids}
        for i, r in enumerate(a):
            pv = next(r[pk] for pk in PKEYS if isinstance(r.get(pk), (dict, list)))
            items = pv.items() if isinstance(pv, dict) else enumerate(pv)
            for k, v in items:
                cols[str(k)][i] = _num(v)
    else:
        t_raw = a
        cols = {}
        for k, v in b.items():
            if len(v) != len(t_raw):
                raise ValueError("plot %r has %d values for %d times" % (k, len(v), len(t_raw)))
            cols[k] = np.array([_num(x) for x in v], dtype=np.float64)
    t = np.array([_num(x) for x in t_raw], dtype=np.float64)
    if np.isnan(t).any():
        raise ValueError("non-numeric time value")
    if len(t) and np.median(t) > 1e11:
        t = np.floor(t / 1000.0)
        notes.append("time looked like milliseconds; divided by 1000")
    t = t.astype(np.int64)
    if len(t) > 1 and (np.diff(t) <= 0).any():
        if len(set(t.tolist())) != len(t):
            raise ValueError("duplicate times in the platform output")
        order = np.argsort(t, kind="stable")
        t = t[order]
        cols = {k: v[order] for k, v in cols.items()}
        notes.append("rows were not in time order; sorted")
    # titles
    id_to_title = {}
    if titles is not None:
        if isinstance(titles, dict):
            id_to_title = {str(k): v for k, v in titles.items()}
        else:
            id_to_title = {k: titles[i] for i, k in enumerate(cols) if i < len(titles)}
    else:
        cands = []
        _candidates(obj, cands)
        best, best_cov = None, 0
        for m in cands:
            cov = sum(1 for k in cols if k in m)
            if cov > best_cov:
                best, best_cov = m, cov
        if best is not None:
            id_to_title = {k: best[k] for k in cols if k in best}
            if best_cov < len(cols):
                notes.append("%d of %d plot ids had no title in the script info; their ids are used" % (len(cols) - best_cov, len(cols)))
        else:
            notes.append("no id->title mapping found; ids are used as titles")
    plots = {}
    for k, v in cols.items():
        title = id_to_title.get(k, k)
        if title in plots:
            raise ValueError("two plots share the title %r (ids %r)" % (title, [i for i, tt in id_to_title.items() if tt == title]))
        plots[title] = v
    return PlatformData(t=t, plots=plots, id_to_title=id_to_title, notes=notes)


def _find_bars(node, depth=0):
    if depth > 8:
        return None
    if isinstance(node, dict):
        has = lambda names: any(n in node and isinstance(node[n], list) for n in names)       # noqa: E731
        if all(has(BAR_ALIASES[k]) for k in "tohlc"):
            return ("columns", node)
        for v in node.values():
            r = _find_bars(v, depth + 1)
            if r is not None:
                return r
    elif isinstance(node, list):
        if node and all(isinstance(x, dict) and _tkey(x) is not None and any(a in x for a in BAR_ALIASES["c"]) for x in node):
            return ("rows", node)
        for v in node:
            r = _find_bars(v, depth + 1)
            if r is not None:
                return r
    return None


def load_bars(src) -> dict:
    """Bar history: rows [{t,o,h,l,c,v}] or columns {t[],o[],h[],l[],c[],v[]} (long names open/high/... accepted). Returns dict t (int64 s), o,h,l,c,v (float64; v NaN if absent)."""
    obj = _load(src)
    found = _find_bars(obj)
    if found is None:
        raise ValueError("no bar history found: expected rows [{t,o,h,l,c,v}] or columns {t:[..],o:[..],...}")
    kind, a = found
    out = {}
    if kind == "rows":
        n = len(a)
        for key, names in BAR_ALIASES.items():
            arr = np.full(n, np.nan)
            for i, r in enumerate(a):
                for nm in names:
                    if nm in r:
                        arr[i] = _num(r[nm])
                        break
            out[key] = arr
    else:
        for key, names in BAR_ALIASES.items():
            nm = next((x for x in names if x in a and isinstance(a[x], list)), None)
            out[key] = np.array([_num(x) for x in a[nm]], dtype=np.float64) if nm else None
        n = len(out["t"])
        if out["v"] is None:
            out["v"] = np.full(n, np.nan)
    t = out["t"]
    if len(t) and np.median(t) > 1e11:
        t = np.floor(t / 1000.0)
    out["t"] = t.astype(np.int64)
    order = np.argsort(out["t"], kind="stable")
    return {k: v[order] for k, v in out.items()}
