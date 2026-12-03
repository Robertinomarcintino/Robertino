"""Helper code of the phase-3 atlas (research/p3_atlas). Synthetic fixtures only; no market data."""
import csv

import numpy as np
import pandas as pd
import pytest

from research.p3_atlas import common as C
from research.p3_atlas import registry_rows, y_yardsticks
from sim.features import atr_wilder
from sim.runners import find_runners


def _h1(start_epoch, hours, n_missing=()):
    t = start_epoch + 3600 * np.arange(hours)
    keep = np.ones(hours, bool)
    keep[list(n_missing)] = False
    t = t[keep]
    k = np.arange(len(t), dtype=float)
    return pd.DataFrame({"time": t, "open": 100 + k, "high": 101 + k, "low": 99 + k, "close": 100.5 + k,
                         "tick_volume": np.full(len(t), 10, np.int64)})


# --- resampling -----------------------------------------------------------------------------
def test_h4_buckets_ohlcv_and_completeness():
    t0 = 14400 * 1000                                   # aligned to a bucket
    h1 = _h1(t0, 10)                                    # 2 full buckets + 2 bars of a third
    h4 = C.resample_h4(h1)
    assert list(h4["time"]) == [t0, t0 + 14400]         # last, partial bucket dropped
    b0 = h1.iloc[:4]
    r = h4.iloc[0]
    assert r["open"] == b0["open"].iloc[0] and r["close"] == b0["close"].iloc[-1]
    assert r["high"] == b0["high"].max() and r["low"] == b0["low"].min() and r["tick_volume"] == 40


def test_h4_last_bucket_kept_when_complete_and_gaps_inside_are_fine():
    t0 = 14400 * 500
    h1 = _h1(t0, 12, n_missing=(1, 2))                  # hours 1,2 absent inside bucket 0 (market closed)
    h4 = C.resample_h4(h1)
    assert list(h4["time"]) == [t0, t0 + 14400, t0 + 28800]
    assert h4["tick_volume"].iloc[0] == 20              # only the 2 existing bars summed
    assert len(C.resample_h4(h1.iloc[:0])) == 0


def test_h4_uses_raw_axis_not_calendar_offset():
    t0 = 14400 * 7 + 3600                               # series starting inside a bucket
    h4 = C.resample_h4(_h1(t0, 12))
    assert (h4["time"] % 14400 == 0).all()


# --- AUC ------------------------------------------------------------------------------------
def test_auc_cases():
    y = np.array([0, 0, 0, 1, 1, 1], bool)
    assert C.auc(np.array([1, 2, 3, 4, 5, 6.0]), y) == 1.0
    assert C.auc(np.array([6, 5, 4, 3, 2, 1.0]), y) == 0.0
    assert C.auc(np.ones(6), y) == 0.5
    x = np.array([1, 2, np.nan, 4, 5, 6.0])
    assert C.auc(x, y) == 1.0                           # NaN dropped
    assert np.isnan(C.auc(np.arange(4.0), np.zeros(4, bool)))
    assert C.auc_directional(0.2) == (0.8, "-")
    assert C.auc_directional(0.7) == (0.7, "+")


def test_auc_matches_pairwise_definition():
    rng = np.random.default_rng(1)
    x = rng.integers(0, 5, 60).astype(float)            # many ties
    y = rng.random(60) < 0.4
    p, n = x[y], x[~y]
    ref = np.mean([(a > b) + 0.5 * (a == b) for a in p for b in n])
    assert C.auc(x, y) == pytest.approx(ref)


# --- variance ratio, sign autocorrelation, persistence ---------------------------------------
def test_variance_ratio():
    rng = np.random.default_rng(2)
    iid = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 20000)))
    assert C.variance_ratio(iid, 4) == pytest.approx(1.0, abs=0.08)
    r = np.zeros(20000)
    e = rng.normal(0, 0.01, 20000)
    for i in range(1, len(r)):
        r[i] = 0.5 * r[i - 1] + e[i]                    # positive autocorrelation
    assert C.variance_ratio(100 * np.exp(np.cumsum(r)), 4) > 1.5
    alt = 100 * np.exp(np.cumsum(0.01 * (-1.0) ** np.arange(2000)))
    assert C.variance_ratio(alt, 4) < 0.1
    assert np.isnan(C.variance_ratio(np.array([1.0, -1.0] * 50), 4))


def test_sign_autocorr():
    # alternating up/down blocks of q bars -> sign flips every block
    q = 4
    steps = np.repeat([1.0, -1.0] * 50, q) * 0.01
    c = 100 * np.exp(np.concatenate(([0.0], np.cumsum(steps))))
    assert C.sign_autocorr(c, q) == pytest.approx(-1.0)
    steps = np.repeat([1.0, 1.0, 1.0, -1.0, -1.0, -1.0] * 20, q) * 0.01
    c2 = 100 * np.exp(np.concatenate(([0.0], np.cumsum(steps))))
    assert C.sign_autocorr(c2, q) > 0.3


def test_tercile_persistence():
    x = np.sin(np.arange(4000) * 2 * np.pi / 800)       # slow: top third persists
    p = C.tercile_persistence(x, 40)
    assert p["n_top_stay"] / p["n_top"] > 0.8 and abs(p["share_top"] - 1 / 3) < 0.02
    rng = np.random.default_rng(3)
    p = C.tercile_persistence(rng.random(30000), 40)
    assert p["n_top_stay"] / p["n_top"] == pytest.approx(1 / 3, abs=0.02)
    assert C.tercile_persistence(np.arange(50.0), 40)["n_top"] == 0


# --- time buckets ---------------------------------------------------------------------------
def test_hour_of_week_and_weekday():
    mon0 = 4 * 86400                                    # 1970-01-05 is a Monday
    assert C.hour_of_week([mon0])[0] == 0
    assert C.hour_of_week([mon0 + 86400 + 5 * 3600])[0] == 24 + 5
    assert C.hour_of_week([mon0 + 6 * 86400 + 23 * 3600])[0] == 167
    assert list(C.weekday_of([mon0, mon0 + 86400 * 4])) == [0, 4]


def test_tom_bucket():
    days = pd.bdate_range("2018-01-01", "2018-03-31")
    t = ((days - pd.Timestamp("1970-01-01")).total_seconds()).to_numpy().astype(np.int64)
    b = C.tom_bucket(t)
    m = pd.Series(days.month, index=range(len(days)))
    assert (b[m == 1] == -1).all()                      # first calendar month excluded
    feb = np.nonzero(m.to_numpy() == 2)[0]
    assert list(b[feb[:3]]) == [0, 0, 0] and list(b[feb[-3:]]) == [1, 1, 1]
    assert set(b[feb[3:-3]]) == {2}


def test_half_index():
    t = np.arange(0, 100)
    h = C.half_index(t)
    assert h[:49].sum() == 0 and h[50:].min() == 1 and h.sum() == 50


# --- bucket statistics and flags ----------------------------------------------------------------
def test_bucket_sums_and_t():
    rng = np.random.default_rng(4)
    x = rng.normal(0.3, 1.0, 400)
    b = np.repeat([0, 1, 2, 3], 100)
    n, s, ss, sa = C.bucket_sums(b, x, 4)
    assert list(n) == [100] * 4
    t = C.t_from_sums(n, s, ss)
    from scipy import stats
    ref = [stats.ttest_1samp(x[b == k], 0).statistic for k in range(4)]
    assert np.allclose(t, ref)
    assert sa[0] == pytest.approx(np.abs(x[:100]).sum())
    n2, *_ = C.bucket_sums(np.array([-1, 0, 0]), np.array([1.0, np.nan, 2.0]), 2)
    assert list(n2) == [1, 0]                           # negative bucket and NaN ignored
    assert np.isnan(C.t_from_sums([5], [1.0], [2.0])[0])  # n < 30


def test_flag_both_halves():
    f = C.flag_both_halves([3.5, 3.5, -4, 2.9, np.nan], [4.0, -3.5, -3.1, 5, 4])
    assert list(f) == [True, False, True, False, False]


def test_corr_or_nan():
    assert C.corr_or_nan([1, 2, 3, 4], [2, 4, 6, 8]) == pytest.approx(1.0)
    assert np.isnan(C.corr_or_nan([1, 1, 1, 1], [1, 2, 3, 4]))


# --- universe ---------------------------------------------------------------------------------
def _uni():
    rows = []
    for i in range(6):
        rows.append(("S%d" % i, "long", "fx_major_minor", 1, 1, 1))
    for i in range(4):
        rows.append(("T%d" % i, "long", "index", 1, 1, 1))
    for i in range(5):
        rows.append(("R%d" % i, "recent", "share_us", 1, 1, 1))
    rows.append(("D0", "long", "duplicate_contract", 1, 1, 1))
    rows.append(("N0", "none", "share_us", 1, 1, 1))
    rows.append(("U0", "long", "fx_major_minor", 0, 1, 1))     # not affordable on H1
    return pd.DataFrame(rows, columns=["symbol", "track", "group", "affordable_H1", "affordable_H4",
                                       "affordable_D1"]).assign(file_name=lambda d: d["symbol"])


def test_universe_selection():
    g = _uni()
    h1 = C.select_universe(g, "H1")
    assert set(h1["track"]) == {"long"} and "D0" not in set(h1["symbol"]) and "U0" not in set(h1["symbol"])
    a = {(tr, grp): len(d) for tr, grp, d in C.active_groups(g, "H1")}
    assert a == {("long", "fx_major_minor"): 6}                  # index has 4 < 5; recent not on H1
    a = {(tr, grp): len(d) for tr, grp, d in C.active_groups(g, "D1")}
    assert ("recent", "share_us") in a and ("long", "index") not in a
    assert all(len(d) >= 5 for *_, d in C.active_groups(g, "H4"))


# --- runners / yardstick masks -------------------------------------------------------------------
def _walk(n=3000, seed=5):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1, n))
    o = np.concatenate(([c[0]], c[:-1]))
    h = np.maximum(o, c) + rng.random(n) * 0.5
    l = np.minimum(o, c) - rng.random(n) * 0.5
    return pd.DataFrame({"time": 3600 * np.arange(n) + 1_000_000_000, "open": o, "high": h, "low": l,
                         "close": c, "tick_volume": np.full(n, 10)})


def test_runner_counts_filter_from_lower_threshold():
    df = _walk()
    A = atr_wilder(df)
    t4 = find_runners(df, A, 4.0, 2.0).table
    t6 = find_runners(df, A, 6.0, 2.0).table
    a = t4[t4["size_atr"] >= 6.0].reset_index(drop=True)
    assert len(a) == len(t6) and (a["start_idx"].to_numpy() == t6["start_idx"].to_numpy()).all()
    assert len(t4) > len(t6)


def test_yardstick_masks_rules():
    n = 400
    c = np.concatenate((np.full(100, 100.0), np.linspace(100, 160, 100), np.linspace(160, 80, 200)))
    df = pd.DataFrame({"time": 3600 * np.arange(n), "open": c, "high": c + 0.2, "low": c - 0.2, "close": c,
                       "tick_volume": np.full(n, 1)})
    m = y_yardsticks.masks(df, 3600)
    ml, ms = m["Y1"]
    assert not ml[:101].any() and ml[101:150].any()              # break of the 55-bar high on the ramp
    assert ms[250:].any() and not ms[:100].any()
    # Y2: exactly one cross up and one cross down, never both on one bar
    y2l, y2s = m["Y2"]
    assert y2l.sum() == 1 and y2s.sum() == 1 and not (y2l & y2s).any()
    # Y4: only at multiples of 60 from index 250
    y4l, y4s = m["Y4"]
    idx = np.nonzero(y4l | y4s)[0]
    assert len(idx) and (idx % 60 == 0).all() and idx.min() >= 250
    # Y3 needs a std > 0 and a >2.5 sigma close
    y3l, y3s = m["Y3"]
    assert not (y3l & y3s).any()


def test_masks_are_causal():
    df = _walk(1500, seed=7)
    full = y_yardsticks.masks(df, 3600)
    cut = 900
    part = y_yardsticks.masks(df.iloc[:cut].reset_index(drop=True), 3600)
    for k in full:
        for a, b in zip(full[k], part[k]):
            assert (a[:cut] == b).all(), k


# --- output and registry -----------------------------------------------------------------------
def test_write_table_header_roundtrip(tmp_path):
    df = pd.DataFrame({"a": [1, 2], "b": [0.123456789, np.nan]})
    p = tmp_path / "t.csv"
    C.write_table(df, p, "run P3-9999 | data abc")
    assert p.read_text().startswith("# run P3-9999 | data abc\n")
    back = C.read_table(p)
    assert list(back["a"]) == [1, 2] and np.isnan(back["b"].iloc[1])


def test_registry_rows_and_append(tmp_path):
    ydf = pd.DataFrame([{"yardstick": "Y1", "tf": "H1", "track": "long", "group": "fx_cross", "leg": "both",
                         "n_trades": 100, "win_rate": 0.4, "profit_factor": 1.1, "reward_risk": 1.6},
                        {"yardstick": "Y1", "tf": "H1", "track": "long", "group": "fx_cross", "leg": "long",
                         "n_trades": 50, "win_rate": 0.4, "profit_factor": 1.1, "reward_risk": 1.6}])
    defs = {"Y1": "text"}
    rows = registry_rows.build_rows(ydf, defs, "P3-0001", "a" * 64, "2026-12-03")
    assert len(rows) == 1 and rows[0]["variant_id"] == "Y1-H1-long:fx_cross"
    assert rows[0]["rules_hash"] == C.sha256_text("text") and rows[0]["data_hash"] == "a" * 16
    reg = tmp_path / "registry.csv"
    head = list(registry_rows.build_rows(ydf, defs, "x", "a" * 64, "d")[0])
    # real header
    real = (C.MT5 / "reports" / "registry.csv").read_text().splitlines()[0]
    reg.write_text(real + "\n")
    assert registry_rows.append(rows, reg) == 1
    assert registry_rows.append(rows, reg) == 0                  # idempotent per (variant, run)
    got = list(csv.DictReader(reg.read_text().splitlines()))
    assert len(got) == 1 and got[0]["max_dd_pct"] == "" and got[0]["passes_gates"] == ""
    assert head and set(head) <= set(real.split(","))
