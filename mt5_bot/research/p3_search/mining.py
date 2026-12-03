# -*- coding: utf-8 -*-
"""Core of the stage-1 discovery search: causal binning, event-study aggregation, weekly clustered t,
survivor rule. Pure array code (no data access) so it can be tested on synthetic fixtures.

STATES. Every feature in ``sim.features.FEATURES`` except ``how`` (hour of week, excluded by the brief).
  continuous  -> causal rolling percentile rank over the trailing ``RANK_WINDOW`` bars of the same
                 instrument (window ends at the current bar, i.e. bars <= i only; NaN until
                 ``RANK_MIN_OBS`` finite values exist). Bins: 0 low (rank < 1/3), 1 mid, 2 high (rank > 2/3).
                 Ties get the average rank.
  discrete    -> own values: hour (0..23), weekday (0..4), flags inside_bar / outside_bar (0/1),
                 ema_agree (-3..3), consec_up / consec_dn (0..5, 5 = "5 or more").
EVENT STUDY. An event is a bar i in a state with a finite outcome (entry at the open of bar i+1).
  Part A / part B split on the ENTRY bar time at ``boundary``; part A additionally requires that the
  trade has EXITED before the boundary (purge of the holding period); part B has no such restriction
  (it starts after the boundary).
WEEKLY t. Events of a cell (all instruments) are grouped by the ISO week of the entry bar; S_w = sum of R of
  the events of that week; weeks with at least one event are the sample (W weeks);
  t = mean(S_w) / (sd(S_w, ddof=1) / sqrt(W)), i.e. the one-sample t of the weekly sums against zero.
  NaN if W < MIN_WEEKS or sd = 0.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from sim import features as F

RANK_WINDOW = 2000
RANK_MIN_OBS = 500
MIN_WEEKS = 10
EXITS = ("T32", "CH3", "T8")
DIRECTIONS = ("long", "short")
P_A_CHANCE = 0.00135          # one-sided P(t >= 3)
P_B_CHANCE = 0.023            # one-sided P(t >= 2)

# survivor rule (fixed by the brief)
A_T_MIN, A_SHARE_MIN, A_N_MIN, A_N_MIN_D1 = 3.0, 0.60, 300, 100
B_T_MIN, B_SHARE_MIN = 2.0, 0.60

DISCRETE = {"hour": 24, "weekday": 5, "inside_bar": 2, "outside_bar": 2, "ema_agree": 7,
            "consec_up": 6, "consec_dn": 6}
EXCLUDED_STATE = ("how",)
STATE_FEATURES = [n for n in F.FEATURES if n not in EXCLUDED_STATE]
ALL_NAME = "ALL"                       # pseudo feature with one bin: the unconditional base rate
ALL_FEATURES = list(F.FEATURES)        # columns of the cached X matrix (ML uses all of them)
CONT_FEATURES = [n for n in F.FEATURES if n not in DISCRETE and n not in EXCLUDED_STATE]
CONT_LABELS = ("low", "mid", "high")
WEEKDAY_LABELS = ("Mon", "Tue", "Wed", "Thu", "Fri")


def n_bins(name: str) -> int:
    if name == ALL_NAME:
        return 1
    return DISCRETE.get(name, 3)


def bin_label(name: str, b: int) -> str:
    if name == ALL_NAME:
        return "all"
    if name in CONT_FEATURES:
        return CONT_LABELS[b]
    if name == "hour":
        return "h%02d" % b
    if name == "weekday":
        return WEEKDAY_LABELS[b]
    if name in ("inside_bar", "outside_bar"):
        return str(b)
    if name == "ema_agree":
        return "%+d" % (b - 3)
    return "5+" if b == 5 else str(b)


def binning_table() -> pd.DataFrame:
    rows = []
    for nm in STATE_FEATURES:
        desc = F.FEATURES[nm][2]
        if nm in DISCRETE:
            rule = {"hour": "own value 0..23 (server time)", "weekday": "own value 0..4 (Mon..Fri; other days not a state)",
                    "inside_bar": "own value 0/1", "outside_bar": "own value 0/1",
                    "ema_agree": "own value -3..+3", "consec_up": "own value, capped: 0,1,2,3,4,5+",
                    "consec_dn": "own value, capped: 0,1,2,3,4,5+"}[nm]
            kind = "discrete"
        else:
            rule = ("causal rolling percentile rank over the trailing %d bars (incl. current), NaN until %d values; "
                    "low < 1/3 <= mid <= 2/3 < high" % (RANK_WINDOW, RANK_MIN_OBS))
            kind = "continuous"
        rows.append({"feature": nm, "kind": kind, "n_bins": n_bins(nm),
                     "bins": ",".join(bin_label(nm, b) for b in range(n_bins(nm))), "rule": rule,
                     "description": desc})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------
# causal binning
# ------------------------------------------------------------------------------------------
def causal_rank(x, window: int = RANK_WINDOW, min_obs: int = RANK_MIN_OBS) -> np.ndarray:
    """Percentile rank (0..1, ties averaged) of x[i] within x[i-window+1 .. i]; NaN until ``min_obs`` finite
    values are in the window. Uses bars <= i only (prefix-invariant)."""
    s = pd.Series(np.asarray(x, dtype=np.float64))
    s = s.where(np.isfinite(s))
    return s.rolling(window, min_periods=min_obs).rank(pct=True, method="average").to_numpy()


def feature_matrix(feat: pd.DataFrame) -> np.ndarray:
    """(n, len(ALL_FEATURES)) float32: continuous features as their causal rank, discrete ones raw."""
    n = len(feat)
    X = np.empty((n, len(ALL_FEATURES)), np.float32)
    for j, nm in enumerate(ALL_FEATURES):
        v = feat[nm].to_numpy(np.float64)
        X[:, j] = (v if (nm in DISCRETE or nm in EXCLUDED_STATE) else causal_rank(v)).astype(np.float32)
    return X


def codes_from_column(name: str, col) -> np.ndarray:
    """Int8 bin codes (-1 = NaN / not a state) of one X column."""
    col = np.asarray(col, dtype=np.float32)
    ok = np.isfinite(col)
    out = np.full(len(col), -1, np.int8)
    if name in CONT_FEATURES:
        lo, hi = np.float32(1.0 / 3.0), np.float32(2.0 / 3.0)
        c = np.where(col < lo, 0, np.where(col > hi, 2, 1))
        out[ok] = c[ok]
    elif name == "weekday":
        m = ok & (col >= 0) & (col <= 4)
        out[m] = col[m].astype(np.int8)
    elif name == "hour":
        m = ok & (col >= 0) & (col <= 23)
        out[m] = col[m].astype(np.int8)
    elif name in ("inside_bar", "outside_bar"):
        m = ok & ((col == 0) | (col == 1))
        out[m] = col[m].astype(np.int8)
    elif name == "ema_agree":
        m = ok & (col >= -3) & (col <= 3)
        out[m] = (col[m] + 3).astype(np.int8)
    elif name in ("consec_up", "consec_dn"):
        m = ok & (col >= 0)
        out[m] = np.minimum(col[m], 5).astype(np.int8)
    else:
        raise KeyError(name)
    return out


def codes_matrix(X: np.ndarray) -> np.ndarray:
    """(n, len(STATE_FEATURES)+1) int8; last column = ALL pseudo feature (0 on every bar)."""
    idx = {nm: j for j, nm in enumerate(ALL_FEATURES)}
    out = np.empty((X.shape[0], len(STATE_FEATURES) + 1), np.int8)
    for k, nm in enumerate(STATE_FEATURES):
        out[:, k] = codes_from_column(nm, X[:, idx[nm]])
    out[:, -1] = 0
    return out


STATE_COLUMNS = STATE_FEATURES + [ALL_NAME]
NBINS = np.array([n_bins(nm) for nm in STATE_COLUMNS])


# ------------------------------------------------------------------------------------------
# time helpers, part split
# ------------------------------------------------------------------------------------------
def week_index(t) -> np.ndarray:
    """ISO week number counted from the first Monday after the epoch (Mon..Sun weeks). Day 0 of the epoch
    is a Thursday, so week = (day + 3) // 7."""
    return ((np.asarray(t, dtype=np.int64) // 86400) + 3) // 7


def split_valid(t, r, bars_held, boundary: int):
    """(valid_A, valid_B) boolean arrays per signal bar i. Finite outcome required; A: entry bar time and exit
    bar time both before ``boundary``; B: entry bar time at or after ``boundary``."""
    t = np.asarray(t, dtype=np.int64)
    n = len(t)
    r = np.asarray(r, dtype=np.float64)
    fin = np.isfinite(r) & np.isfinite(bars_held)
    i = np.arange(n)
    bh = np.where(fin, bars_held, 0).astype(np.int64)
    entry_t = t[np.minimum(i + 1, n - 1)]
    exit_t = t[np.minimum(i + bh, n - 1)]
    fin = fin & (i + 1 <= n - 1)
    return fin & (entry_t < boundary) & (exit_t < boundary), fin & (entry_t >= boundary)


# ------------------------------------------------------------------------------------------
# weekly clustered t
# ------------------------------------------------------------------------------------------
def weekly_t(S: np.ndarray, N: np.ndarray, min_weeks: int = MIN_WEEKS):
    """Rows = definitions, columns = weeks. S = sum of R, N = event count per (row, week).
    Returns (t, W). t = mean(S_w) / (sd(S_w) / sqrt(W)) over weeks with N > 0."""
    S = np.asarray(S, dtype=np.float64)
    W = (np.asarray(N) > 0).sum(axis=1).astype(np.float64)
    tot = S.sum(axis=1)
    ss = (S * S).sum(axis=1)
    with np.errstate(all="ignore"):
        mean = tot / W
        var = (ss - W * mean * mean) / (W - 1.0)
        t = mean / np.sqrt(var / W)
    t = np.where((W >= min_weeks) & (var > 1e-12), t, np.nan)
    return t, W


def weekly_t_events(week, r, min_weeks: int = MIN_WEEKS):
    """Same statistic for a flat event list (used by 1c and tests): returns (t, W, mean R)."""
    week = np.asarray(week, dtype=np.int64)
    r = np.asarray(r, dtype=np.float64)
    if len(r) == 0:
        return np.nan, 0, np.nan
    w, inv = np.unique(week, return_inverse=True)
    S = np.bincount(inv, r, len(w))[None, :]
    N = np.bincount(inv, minlength=len(w))[None, :]
    t, W = weekly_t(S, N, min_weeks)
    return float(t[0]), int(W[0]), float(r.mean())


# ------------------------------------------------------------------------------------------
# aggregation
# ------------------------------------------------------------------------------------------
class CellAgg:
    """Accumulates, for one cell, the per-definition sums of one or more (key) series.
    key = any hashable, e.g. (exit, direction, part). Feature columns follow STATE_COLUMNS unless ``nbins``
    is given (tests)."""

    def __init__(self, week0: int, n_weeks: int, nbins=None):
        self.nbins = np.asarray(NBINS if nbins is None else nbins)
        self.off = np.concatenate(([0], np.cumsum(self.nbins))).astype(np.int64)
        self.tot = int(self.off[-1])
        self.w0, self.nw = int(week0), int(n_weeks)
        self.acc = {}

    def _slot(self, key):
        if key not in self.acc:
            z = lambda: np.zeros(self.tot)          # noqa: E731
            self.acc[key] = {"n": z(), "s": z(), "gp": z(), "gl": z(), "nwin": z(), "nneg": z(),
                             "ni": z(), "np": z(), "S": np.zeros((self.tot, self.nw)),
                             "N": np.zeros((self.tot, self.nw), np.int32)}
        return self.acc[key]

    def add(self, key, codes, r, week, valid):
        """One instrument. codes (n, F) int8 (-1 = no state); r float (valid rows finite); week absolute week
        index per row (of the ENTRY bar); valid bool."""
        a = self._slot(key)
        r = np.where(valid, r, 0.0)
        for f in range(len(self.nbins)):
            c = codes[:, f]
            sel = valid & (c >= 0)
            if not sel.any():
                continue
            cs = c[sel].astype(np.int64)
            rs = r[sel]
            nb = int(self.nbins[f])
            o = int(self.off[f])
            w = (week[sel] - self.w0).astype(np.int64)
            n = np.bincount(cs, minlength=nb)
            s = np.bincount(cs, rs, nb)
            pos = rs > 0
            neg = rs < 0
            a["n"][o:o + nb] += n
            a["s"][o:o + nb] += s
            a["gp"][o:o + nb] += np.bincount(cs, np.where(pos, rs, 0.0), nb)
            a["gl"][o:o + nb] += np.bincount(cs, np.where(neg, rs, 0.0), nb)
            a["nwin"][o:o + nb] += np.bincount(cs, pos.astype(np.float64), nb)
            a["nneg"][o:o + nb] += np.bincount(cs, neg.astype(np.float64), nb)
            a["ni"][o:o + nb] += (n > 0)
            a["np"][o:o + nb] += (s > 0)
            k2 = cs * self.nw + w
            a["S"][o:o + nb] += np.bincount(k2, rs, nb * self.nw).reshape(nb, self.nw)
            a["N"][o:o + nb] += np.bincount(k2, minlength=nb * self.nw).reshape(nb, self.nw).astype(np.int32)

    def stats(self, key) -> dict:
        """Arrays of length ``tot``: n, mean, t, weeks, share_pos, n_inst, win_rate, pf, rr (+ raw sums)."""
        a = self._slot(key)
        n = a["n"]
        with np.errstate(all="ignore"):
            mean = a["s"] / n
            share = a["np"] / a["ni"]
            wr = a["nwin"] / n
            pf = np.where(a["gl"] < 0, a["gp"] / -a["gl"], np.where(a["gp"] > 0, np.inf, np.nan))
            rr = (a["gp"] / a["nwin"]) / (-a["gl"] / a["nneg"])
        t, W = weekly_t(a["S"], a["N"])
        return {"n": n, "mean": mean, "t": t, "weeks": W, "share_pos": share, "n_inst": a["ni"],
                "win_rate": wr, "pf": pf, "rr": rr, "s": a["s"], "gp": a["gp"], "gl": a["gl"],
                "nwin": a["nwin"], "nneg": a["nneg"]}

    def feature_of_row(self):
        """(feature name, bin code) for every row of the flat arrays."""
        names, bins = [], []
        for f, nm in enumerate(STATE_COLUMNS if len(self.nbins) == len(STATE_COLUMNS) else
                               ["f%d" % k for k in range(len(self.nbins))]):
            for b in range(int(self.nbins[f])):
                names.append(nm)
                bins.append(b)
        return np.array(names), np.array(bins)


# ------------------------------------------------------------------------------------------
# rule and chance expectations
# ------------------------------------------------------------------------------------------
def pass_a(df: pd.DataFrame, tf_col="tf") -> np.ndarray:
    nmin = np.where(df[tf_col] == "D1", A_N_MIN_D1, A_N_MIN)
    with np.errstate(invalid="ignore"):
        return ((df["mean_r_A"] > 0) & (df["t_A"] >= A_T_MIN) & (df["n_A"] >= nmin)
                & (df["share_pos_A"] >= A_SHARE_MIN)).to_numpy()


def pass_b(df: pd.DataFrame) -> np.ndarray:
    with np.errstate(invalid="ignore"):
        return ((df["mean_r_B"] > 0) & (df["t_B"] >= B_T_MIN) & (df["share_pos_B"] >= B_SHARE_MIN)).to_numpy()


def chance_expectations(n_defs: float) -> tuple:
    """(expected to pass A by chance, expected to survive by chance) = n x 0.00135, then x 0.023."""
    a = n_defs * P_A_CHANCE
    return a, a * P_B_CHANCE
