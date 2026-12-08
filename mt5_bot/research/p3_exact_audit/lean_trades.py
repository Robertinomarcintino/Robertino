# -*- coding: utf-8 -*-
"""Bounded-memory reading of the per-trade file of a run (I-067), shared by the audit scripts. Same rows, same order and same values as `pd.read_csv(path, comment="#")` followed by a zone filter,
but read in chunks, only the columns asked for, and the text columns held as categories whose categories are sorted (so a group-by on them gives the same order as on the strings).
The pattern is that of `read_trades` in describe_against_luck.py (which is left as it is)."""
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.api.types import union_categoricals


def read_trades_lean(path, usecols, zones=None, cat_cols=("unit_id",), chunk: int = 2_000_000, prep=None, keep=None) -> pd.DataFrame:
    """The trades of a run, in file order. `usecols`: columns kept (the zone column is read for the filter and dropped again unless asked for). `zones`: keep only these zone values (None: all rows).
    `cat_cols`: text columns held as categories with sorted categories. `prep(chunk)`: optional function applied to each chunk after the zone filter (for a derived column, so the source column need not be kept);
    it must return a frame with the columns that are to be kept. `keep(chunk)`: optional function giving a boolean mask of the rows of the chunk to keep (applied after the zone filter, before `prep`)."""
    cols = list(usecols)
    read_cols = cols + (["zone"] if zones is not None and "zone" not in cols else [])
    frames, cats = [], {c: [] for c in cat_cols}
    for ch in pd.read_csv(path, comment="#", usecols=read_cols, chunksize=chunk):
        if zones is not None:
            ch = ch[ch["zone"].isin(list(zones))]
        if keep is not None:
            ch = ch[keep(ch).to_numpy()]
        if prep is not None:
            ch = prep(ch)
        for c in cat_cols:
            cats[c].append(pd.Categorical(ch[c].astype(object)))
        kept = [c for c in ch.columns if c not in cat_cols and (c in cols or prep is not None)]
        frames.append(ch[kept])
    if not frames:
        return pd.DataFrame(columns=cols)
    tr = pd.concat(frames, ignore_index=True)
    for c in cat_cols:
        tr[c] = union_categoricals(cats[c], sort_categories=True)
    return tr


def by_unit_category(tr: pd.DataFrame, of_unit, col: str = "unit_id") -> pd.Categorical:
    """A per-trade category from a function of the unit id, computed once per distinct unit (sorted categories; a unit without a value (None) gives a missing value)."""
    cats = tr[col].cat.categories
    vals = [of_unit(u) for u in cats]
    names = sorted({v for v in vals if v is not None})
    pos = {v: i for i, v in enumerate(names)}
    code_of_cat = np.array([pos[v] if v is not None else -1 for v in vals] + [-1], dtype=np.int32 if len(names) > 30_000 else np.int16)    # the last entry is the code of a missing unit (-1 indexes it)
    return pd.Categorical.from_codes(code_of_cat[tr[col].cat.codes.to_numpy()], categories=names)


def small_int(s: pd.Series) -> pd.Series:
    """An integer column whose values fit in one byte (zone, side) as int8, otherwise unchanged. Only for columns that serve as group keys: the groups and their order are the same."""
    if s.dtype.kind in "iu" and len(s) and -128 <= int(s.min()) and int(s.max()) <= 127:
        return s.astype("int8")
    return s


def instrument_plan(path, zones, instrument_of_unit, budget_rows: int = 4_000_000, chunk: int = 2_000_000):
    """For a script that works instrument by instrument: one pass over the unit ids only, then the instruments (sorted) cut into batches of at most `budget_rows` selected rows each (an instrument alone
    above the budget is a batch of its own). Returns (batches, unit_instrument): the list of lists of instruments, and {unit id: instrument} for the units with rows. `instrument_of_unit(unit id)` gives the
    instrument or None (rows of such a unit are left out)."""
    u = read_trades_lean(path, ["unit_id"], zones=zones, cat_cols=("unit_id",), chunk=chunk)
    cats = u["unit_id"].cat.categories
    n_per = np.bincount(u["unit_id"].cat.codes.to_numpy(), minlength=len(cats))
    inst = [instrument_of_unit(c) for c in cats]
    counts = {}
    for i, n in zip(inst, n_per):
        if i is not None and n:
            counts[i] = counts.get(i, 0) + int(n)
    batches, cur, size = [], [], 0
    for sym in sorted(counts):
        if cur and size + counts[sym] > budget_rows:
            batches.append(cur)
            cur, size = [], 0
        cur.append(sym)
        size += counts[sym]
    if cur:
        batches.append(cur)
    return batches, {c: i for c, i in zip(cats, inst) if i is not None}


def read_instrument_batch(path, usecols, zones, unit_instrument, instruments, cat_cols=("unit_id",), chunk: int = 2_000_000) -> pd.DataFrame:
    """The rows of the given instruments (by the {unit id: instrument} map of `instrument_plan`), as `read_trades_lean`."""
    inst = set(instruments)
    return read_trades_lean(path, usecols, zones=zones, cat_cols=cat_cols, chunk=chunk, keep=lambda ch: ch["unit_id"].map(unit_instrument).isin(inst))
