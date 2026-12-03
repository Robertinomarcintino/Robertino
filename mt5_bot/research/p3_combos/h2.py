# -*- coding: utf-8 -*-
"""H2 context model (programme v1.10 s3h). Order of the code flow (asserted):
 1. load the part-A sample of a timeframe (rows whose ENTRY time is before their cell's boundary); part B is not loaded
 2. cut = two-thirds quantile of the signal dates of part A; fit on signal dates <= cut; the last third (> cut) gives thresholds
 3. fit, take thresholds, FREEZE (guard); only then part B rows are read and every signal is scored, once
 4. rules K1-K3 are simulated from the stored predictions; judging reads last third of A and part B separately."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance

from research.p3_setups.sim import stats
from research.p3_setups.sim.pipeline import cell_dir

from . import features as FT

SEED = 20261212
MODEL_PARAMS = dict(max_iter=200, learning_rate=0.05, max_depth=4, min_samples_leaf=200, l2_regularization=1.0, random_state=SEED,
                    early_stopping=False, categorical_features=FT.CATEGORICAL)
QUANTILES = {"K1": 0.90, "K2": 0.75}
N_MIN_LAST_A, N_MIN_LAST_A_D1 = 100, 40
T_MIN_LAST_A = 2.0


class PartBGuard:
    """Part B rows may be read only after the model and the thresholds are frozen."""

    def __init__(self):
        self.frozen = False
        self.b_reads = 0

    def freeze(self):
        self.frozen = True

    def read_b(self):
        assert self.frozen, "part B touched before the model and the thresholds were frozen"
        self.b_reads += 1


def load_rows(raw, tf, cells: list, part: str, guard: PartBGuard, with_pred: bool = False) -> dict:
    """Filled alone-E1 net-of-costs rows of one timeframe (every base signal that produced a trade), part "A" or "B" by ENTRY time against the
    cell's boundary. cells: [{track, group, names, boundary_epoch, cell_id}]. Part B needs a frozen guard."""
    assert part in ("A", "B")
    if part == "B":
        guard.read_b()
    cols = {k: [] for k in ("X", "y", "t_sig", "t_ent", "cell", "inst", "agree", "levels", "sno", "side", "pred")}
    gi = 0
    for ci, c in enumerate(cells):
        d = cell_dir(raw, tf, c["track"], c["group"])
        for nm in c["names"]:
            with np.load(d / (nm + ".h2.npz")) as z:
                if len(z["X"]):
                    ok = z["status_n"] == 0
                    te = z["t_ent_n"]
                    pm = (te < c["boundary_epoch"]) if part == "A" else (te >= c["boundary_epoch"])
                    m = ok & pm
                    if m.any():
                        if with_pred:
                            cols["pred"].append(np.load(d / (nm + ".pred.npy"))[m])
                        cols["X"].append(z["X"][m])
                        cols["y"].append(z["r_n"][m].astype(np.float64))
                        cols["t_sig"].append(z["t_sig"][m])
                        cols["t_ent"].append(te[m])
                        cols["agree"].append(z["agree"][m])
                        cols["levels"].append(z["levels"][m])
                        cols["sno"].append(z["sno"][m])
                        cols["side"].append(z["s_side"][m])
                        cols["cell"].append(np.full(int(m.sum()), ci, np.int32))
                        cols["inst"].append(np.full(int(m.sum()), gi, np.int32))
            gi += 1
    out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in cols.items()}
    if not with_pred:
        out.pop("pred")
    if not len(out["y"]):
        out["X"] = np.zeros((0, len(FT.NAMES)), np.float32)
    return out


def split_thirds(t_sig_A: np.ndarray):
    """(cut, fit mask, last-third mask) of the part-A rows: cut = two-thirds quantile of the signal dates; fit = signal date <= cut."""
    cut = float(np.quantile(np.asarray(t_sig_A, np.float64), 2.0 / 3.0))
    fit = np.asarray(t_sig_A) <= cut
    return cut, fit, ~fit


class Frozen:
    def __init__(self, model, cut, thresholds, tf):
        self.model, self.cut, self.thresholds, self.tf = model, cut, dict(thresholds), tf
        self.frozen = True

    def predict(self, X):
        return self.model.predict(np.asarray(X, np.float64)).astype(np.float32)


def fit_and_freeze(rowsA: dict, tf: str, guard: PartBGuard, boundary_of_row=None) -> tuple:
    """Fit on the first two thirds of part A, thresholds on the last third; then freeze. Returns (Frozen, last-third mask, predictions there)."""
    assert not guard.frozen
    if boundary_of_row is not None:
        assert (rowsA["t_ent"] < boundary_of_row).all(), "a part-B row is among the part-A rows"
    cut, fit, last = split_thirds(rowsA["t_sig"])
    model = HistGradientBoostingRegressor(**MODEL_PARAMS)
    model.fit(np.asarray(rowsA["X"][fit], np.float64), rowsA["y"][fit])
    p_last = model.predict(np.asarray(rowsA["X"][last], np.float64)).astype(np.float32)
    thr = {k: float(np.quantile(p_last, q)) for k, q in QUANTILES.items()}
    thr["K3"] = 0.0
    guard.freeze()
    return Frozen(model, cut, thr, tf), last, p_last


def rank_corr(pred, y) -> float:
    from scipy.stats import spearmanr
    if len(pred) < 3:
        return float("nan")
    return float(spearmanr(pred, y).statistic)


def decile_table(pred, y, tf, label) -> pd.DataFrame:
    """Mean R by decile of the prediction (deciles of the given sample's own predictions)."""
    pred = np.asarray(pred, np.float64)
    y = np.asarray(y, np.float64)
    if len(pred) < 10:
        return pd.DataFrame()
    edges = np.quantile(pred, np.linspace(0, 1, 11))
    k = np.clip(np.searchsorted(edges[1:-1], pred, side="right"), 0, 9)
    rows = []
    for q in range(10):
        m = k == q
        rows.append({"tf": tf, "sample": label, "decile": q + 1, "n": int(m.sum()), "mean_pred": float(pred[m].mean()) if m.any() else np.nan,
                     "mean_r": float(y[m].mean()) if m.any() else np.nan})
    return pd.DataFrame(rows)


def importance_table(frozen: Frozen, rows: dict, last: np.ndarray, tf: str, n_repeats: int = 3) -> pd.DataFrame:
    X = np.asarray(rows["X"][last], np.float64)
    y = rows["y"][last]
    pi = permutation_importance(frozen.model, X, y, n_repeats=n_repeats, random_state=SEED, scoring="neg_mean_squared_error", n_jobs=1)
    return pd.DataFrame({"tf": tf, "feature": FT.NAMES, "importance_mse_increase": pi.importances_mean, "std": pi.importances_std})


def nmin_last_a(tf: str) -> int:
    return N_MIN_LAST_A_D1 if tf == "D1" else N_MIN_LAST_A


def judge_rows(tf, cell_info: dict, rule: str, tr: dict, cut: float, boundary: int) -> dict:
    """Statistics of one rule in one cell. tr: trades of the cell (arrays r, t_entry, t_sig, inst, stop_a, floor). Last third of A = entry
    before the boundary and signal date after the cut; part B = entry at or after the boundary."""
    out = {}
    for tag, m in (("L", (tr["t_entry"] < boundary) & (tr["t_sig"] > cut)), ("B", tr["t_entry"] >= boundary), ("all", np.ones(len(tr["r"]), bool))):
        b = stats.block(tr["r"][m], tr["t_entry"][m], tr["inst"][m], tr["stop_a"][m], tr["floor"][m])
        for k in ("n", "mean_r", "win_rate", "pf", "t_weekly", "share_inst_pos", "n_inst"):
            out["%s_%s" % (k, tag)] = b[k]
    nmin = nmin_last_a(tf)
    with np.errstate(invalid="ignore"):
        out["pass_L"] = bool(out["n_L"] >= nmin and out["mean_r_L"] > 0 and out["t_weekly_L"] >= T_MIN_LAST_A)
    out["reward_risk_all"] = stats.reward_risk(tr["r"])
    out["pass_B"] = bool(stats.pass_b(out["n_B"], out["mean_r_B"], out["t_weekly_B"], out["share_inst_pos_B"], tf))
    out["survivor"] = bool(out["pass_L"] and out["pass_B"])
    return out
