# -*- coding: utf-8 -*-
"""s3aa part 2 (COUNTED): models L and G, walk-forward in part A, thresholds from strictly earlier predictions, frozen model for part B, trades through the screening
kernel. Library only; the run is ``run_part2.py``.

Everything that decides what a fit may see is in this file and is tested (tests/test_p3_backward.py):
  * training rows of the fit at date F: bars with t < F whose label window ends before F (reach_t < F), features finite, label known;
  * fifth limits of the fit at F: per instrument, from feature rows with t < F only (at least MIN_LIMIT_BARS of them, else the instrument is not used at F);
  * threshold of a prediction = nearest-rank percentile of all walk-forward predictions at strictly earlier bar times (at least MIN_EARLIER of them);
  * part B comes only from ``cell.PartBGuard`` after ``freeze()``."""
from __future__ import annotations

import numpy as np
import numba as nb
import pandas as pd
from scipy import sparse
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression

MIN_EARLIER = 1000          # predictions needed before a threshold exists (B-13)
MIN_LIMIT_BARS = 100        # bars an instrument needs before F to get fifth limits (B-16)
NBINS = 5
SEC_YEAR = 31557600
MODELS = ("L", "G")
THRESHOLDS = (("T5", 95), ("T1", 99))
SIDES = (("long", "UP", 1), ("short", "DOWN", 2))        # (name, label name, label code); trade side +1 / -1
G_PARAMS = dict(max_depth=3, max_iter=200, learning_rate=0.05, min_samples_leaf=200, early_stopping=False, random_state=0)
L_PARAMS = dict(C=1.0, solver="lbfgs", max_iter=1000)


# ------------------------------------------------------------------------------------------ fit dates (B-11, D-070)
def _ts(x) -> int:
    return int(pd.Timestamp(x).value // 10 ** 9)


def fit_dates(t_start: int, bnd: int) -> tuple:
    """(fit dates, rule text). Part A of five years or more: first fit after max(3 years, 30% of part A) at the next calendar-year end, then every calendar-year
    end. Shorter part A (D-070): first fit after 12 months at the next half-year end (1 Jan / 1 Jul), then every half-year end. Dates before ``bnd`` only."""
    span = bnd - t_start
    s = pd.Timestamp(t_start, unit="s")
    if span >= 5 * SEC_YEAR:
        cand = max(_ts(s + pd.DateOffset(years=3)), t_start + int(0.3 * span))
        cands = [pd.Timestamp(y, 1, 1) for y in range(s.year, pd.Timestamp(bnd, unit="s").year + 2)]
        rule = "text rule: first fit after max(3 years, 30%) of part A, then calendar-year ends"
    else:
        cand = _ts(s + pd.DateOffset(months=12))
        cands = [pd.Timestamp(y, m, 1) for y in range(s.year, pd.Timestamp(bnd, unit="s").year + 2) for m in (1, 7)]
        rule = "D-070 short rule: first fit after 12 months, then calendar half-year ends"
    out = [_ts(c) for c in cands if cand <= _ts(c) < bnd]
    return out, rule


# ------------------------------------------------------------------------------------------ fifths
def limits_at(X: np.ndarray, inst: np.ndarray, t: np.ndarray, F: int, n_inst: int, featok: np.ndarray) -> list:
    """Per instrument: list (one array per feature) of the unique 20/40/60/80% quantiles of the feature rows with t < F; None when fewer than MIN_LIMIT_BARS rows."""
    out = []
    pre = featok & (t < F)
    for ii in range(n_inst):
        m = pre & (inst == ii)
        if m.sum() < MIN_LIMIT_BARS:
            out.append(None)
            continue
        Xi = X[m].astype(np.float64)
        out.append([np.unique(np.quantile(Xi[:, j], [0.2, 0.4, 0.6, 0.8])) for j in range(X.shape[1])])
    return out


def onehot(X: np.ndarray, inst: np.ndarray, lims: list):
    """Sparse one-hot of the fifth of every feature (columns j * 5 + bin). Rows of instruments without limits must not be passed."""
    n, nf = X.shape
    cols = np.empty((n, nf), np.int64)
    for ii in np.unique(inst):
        m = inst == ii
        for j in range(nf):
            cols[m, j] = j * NBINS + np.searchsorted(lims[ii][j], X[m, j], side="right")
    rows = np.repeat(np.arange(n), nf)
    return sparse.csr_matrix((np.ones(n * nf, np.float32), (rows, cols.ravel())), shape=(n, nf * NBINS))


# ------------------------------------------------------------------------------------------ one fit
def training_mask(A: dict, F: int, elig: np.ndarray) -> np.ndarray:
    """Rows a fit at date F may use: bar before F, label window over before F, features finite, label known, instrument has limits."""
    return A["featok"] & A["valid"] & (A["t"] < F) & (A["reach_t"] >= 0) & (A["reach_t"] < F) & elig[A["inst"]]


class Fit:
    def __init__(self, kind, model, lims, elig, n_train, n_pos, converged):
        self.kind, self.model, self.lims, self.elig, self.n_train, self.n_pos, self.converged = kind, model, lims, elig, n_train, n_pos, converged

    def predict(self, X, inst) -> np.ndarray:
        if self.kind == "L":
            return self.model.predict_proba(onehot(X, inst, self.lims))[:, 1]
        return self.model.predict_proba(X)[:, 1]


def fit_at(A: dict, F: int, kind: str, code: int, n_inst: int):
    """Fit model ``kind`` for label ``code`` at date F. None if the fit is impossible (a single class or no rows)."""
    import warnings
    from sklearn.exceptions import ConvergenceWarning
    lims = limits_at(A["X"], A["inst"], A["t"], F, n_inst, A["featok"])
    elig = np.array([x is not None for x in lims])
    m = training_mask(A, F, elig)
    if m.sum() == 0:
        return None
    y = (A["lab"][m] == code).astype(np.int8)
    if y.min() == y.max():
        return None
    conv = True
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        if kind == "L":
            mdl = LogisticRegression(**L_PARAMS).fit(onehot(A["X"][m], A["inst"][m], lims), y)
        else:
            mdl = HistGradientBoostingClassifier(**G_PARAMS).fit(A["X"][m], y)
        conv = not any(issubclass(x.category, ConvergenceWarning) for x in w)
    return Fit(kind, mdl, lims, elig, int(m.sum()), int(y.sum()), conv)


def walk_forward(A: dict, fdates: list, bnd: int, kind: str, code: int, n_inst: int) -> dict:
    """Predictions of part-A rows in the blocks [F_k, F_k+1) (the last block ends at bnd). Returns rows (indices into A), preds, sorted by bar time, plus fit log."""
    rows, preds, log = [], [], []
    for k, F in enumerate(fdates):
        Fn = fdates[k + 1] if k + 1 < len(fdates) else bnd
        ft = fit_at(A, F, kind, code, n_inst)
        if ft is None:
            log.append({"fit_date": F, "n_train": 0, "n_pos": 0, "n_pred": 0, "converged": True})
            continue
        pm = A["featok"] & A["valid"] & (A["t"] >= F) & (A["t"] < Fn) & ft.elig[A["inst"]]
        idx = np.nonzero(pm)[0]
        if len(idx):
            rows.append(idx)
            preds.append(ft.predict(A["X"][idx], A["inst"][idx]))
        log.append({"fit_date": F, "n_train": ft.n_train, "n_pos": ft.n_pos, "n_pred": int(len(idx)), "converged": ft.converged})
    if rows:
        rows, preds = np.concatenate(rows), np.concatenate(preds)
        o = np.lexsort((rows, A["t"][rows]))
        rows, preds = rows[o], preds[o]
    else:
        rows, preds = np.zeros(0, np.int64), np.zeros(0)
    return {"rows": rows, "preds": preds, "log": log}


# ------------------------------------------------------------------------------------------ thresholds from strictly earlier predictions
@nb.njit(cache=True)
def _kth(tree, n, k):
    pos = 0
    step = 1
    while step * 2 <= n:
        step *= 2
    while step > 0:
        nxt = pos + step
        if nxt <= n and tree[nxt] < k:
            pos = nxt
            k -= tree[nxt]
        step //= 2
    return pos + 1            # 1-based position of the k-th smallest


@nb.njit(cache=True)
def _earlier(tt, p, sorted_vals, rank, pcts, min_n, out):
    m = len(p)
    tree = np.zeros(m + 1, np.int64)
    inserted = 0
    i = 0
    while i < m:
        j = i
        while j < m and tt[j] == tt[i]:
            j += 1
        if inserted >= min_n:
            for q in range(len(pcts)):
                k = (pcts[q] * inserted + 99) // 100          # nearest rank, integer arithmetic
                pos = _kth(tree, m, k)
                v = sorted_vals[pos - 1]
                for r in range(i, j):
                    out[r, q] = v
        for r in range(i, j):
            x = rank[r] + 1
            while x <= m:
                tree[x] += 1
                x += x & (-x)
        inserted += j - i
        i = j


def earlier_thresholds(t_sorted: np.ndarray, p: np.ndarray, pcts=(95, 99), min_n: int = MIN_EARLIER) -> np.ndarray:
    """(m, len(pcts)) thresholds. Row r: nearest-rank percentile of the predictions with bar time strictly before t_sorted[r]; NaN while fewer than min_n of them.
    ``t_sorted`` ascending."""
    m = len(p)
    out = np.full((m, len(pcts)), np.nan)
    if m == 0:
        return out
    order = np.argsort(p, kind="stable")
    rank = np.empty(m, np.int64)
    rank[order] = np.arange(m)
    _earlier(np.ascontiguousarray(t_sorted, np.int64), np.ascontiguousarray(p, np.float64), np.ascontiguousarray(p[order], np.float64), rank,
             np.asarray(pcts, np.int64), int(min_n), out)
    return out


def percentile_nearest(p: np.ndarray, pct: int) -> float:
    """Nearest-rank percentile of all values (the part-B threshold from all part-A walk-forward predictions)."""
    if len(p) == 0:
        return np.nan
    s = np.sort(p)
    return float(s[(pct * len(s) + 99) // 100 - 1])


# ------------------------------------------------------------------------------------------ importance of features
def feature_importance(ft: Fit, A: dict, names: list, code: int, seed: int = 0, n_max: int = 20000) -> pd.DataFrame:
    """L: sum of |coefficient| over the five columns of a feature. G: permutation importance (rise of log loss when the feature is shuffled) on up to n_max training rows
    of the frozen model, IN SAMPLE (descriptive only)."""
    nf = len(names)
    if ft is None:
        return pd.DataFrame({"feature": names, "importance": np.nan})
    if ft.kind == "L":
        w = np.abs(ft.model.coef_[0]).reshape(nf, NBINS).sum(axis=1)
        return pd.DataFrame({"feature": names, "importance": w})
    m = np.nonzero(training_mask(A, A["F_final"], ft.elig))[0]
    rng = np.random.default_rng(seed)
    if len(m) > n_max:
        m = np.sort(rng.choice(m, n_max, replace=False))
    X, y = A["X"][m], (A["lab"][m] == code).astype(int)

    def ll(Xv):
        p = np.clip(ft.model.predict_proba(Xv)[:, 1], 1e-9, 1 - 1e-9)
        return float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean())
    base = ll(X)
    out = []
    for j in range(nf):
        Xs = X.copy()
        Xs[:, j] = X[rng.permutation(len(X)), j]
        out.append(ll(Xs) - base)
    return pd.DataFrame({"feature": names, "importance": out})


# ------------------------------------------------------------------------------------------ one cell: walk-forward, freeze, part B
def process_cell(A: dict, guard, fdates: list, bnd: int, n_inst: int, names: list) -> dict:
    """A: part-A arrays (X, lab, reach_t, t, inst, valid, featok, loc). guard: ``cell.PartBGuard`` holding the part-B arrays of the same keys. Order is fixed in
    code: walk-forward and final fits of ALL four model x side combinations, thresholds, then ``guard.freeze()``, then the one ``guard.take()``."""
    A["F_final"] = bnd
    wf, fin, thr_final, imp = {}, {}, {}, {}
    for kind in MODELS:
        for sname, lname, code in SIDES:
            key = (kind, sname)
            w = walk_forward(A, fdates, bnd, kind, code, n_inst)
            w["thr"] = earlier_thresholds(A["t"][w["rows"]], w["preds"], [p for _, p in THRESHOLDS])
            wf[key] = w
            fin[key] = fit_at(A, bnd, kind, code, n_inst)
            thr_final[key] = [percentile_nearest(w["preds"], p) for _, p in THRESHOLDS] if len(w["preds"]) >= MIN_EARLIER else [np.nan, np.nan]
            imp[key] = feature_importance(fin[key], A, names, code)
    guard.freeze()
    B = guard.take()
    predB = {}
    for key, ft in fin.items():
        if ft is None:
            predB[key] = (np.zeros(0, np.int64), np.zeros(0))
            continue
        m = np.nonzero(B["featok"] & B["valid"] & ft.elig[B["inst"]])[0]
        predB[key] = (m, ft.predict(B["X"][m], B["inst"][m]) if len(m) else np.zeros(0))
    return {"wf": wf, "final": fin, "thr_final": thr_final, "importance": imp, "B": B, "predB": predB}
