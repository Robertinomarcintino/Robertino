import json

import numpy as np
import pandas as pd
import pytest

from pipe import configs, data, pairs as pr, resample as rs, run_stage, splits
from sim import fastsim as fs

SPL = "runs/P1-0002/splits.parquet"


def test_split_arithmetic():
    n = 12000
    ts = (np.datetime64("2024-09-01", "ns").astype(np.int64) + np.arange(n) * 3600 * 10**9)
    d = splits.compute_split(ts, 500, pr.PAIRS["4H-1H"], ts[-1], ts[0], 0.0, 0)
    last = pd.Timestamp(int(ts[-1]))
    assert d["t_vault_end"] >= (last - pd.DateOffset(months=3)).value > ts[d["i_vault_end"] - 1]
    m = d["i_vault_end"] - 600
    assert d["i_train_end"] == 600 + int(m * .55) and d["i_val_end"] == d["i_train_end"] + int(m * .25)
    assert d["eligible"]
    dm = splits.compute_split(ts, 500, pr.PAIRS["1H-5m"], ts[-1], ts[0], 0.0, 0)
    m = n - 600
    assert dm["i_vault_end"] == n and dm["i_train_end"] == 600 + m // 2 and dm["i_val_end"] == dm["i_train_end"] + m // 4
    assert not splits.compute_split(ts[:1500], 500, pr.PAIRS["4H-1H"], 0, 0, 0.0, 0)["eligible"]   # span < 15 mo
    assert not splits.compute_split(ts, 100, pr.PAIRS["4H-1H"], 0, 0, 0.0, 0)["eligible"]           # signal bars
    assert not splits.compute_split(ts[:3500], 500, pr.PAIRS["1H-5m"], 0, 0, 0.02, 0)["eligible"]    # quality


def test_refuses_sealed_windows(tmp_path):
    for w in ("vault", "test", "holdout"):
        with pytest.raises(SystemExit) as e:
            run_stage.main(["--window", w, "--out", str(tmp_path)])
        assert "REFUSED" in str(e.value)


def test_configs_registered():
    c = configs.load_configs("runs/P1-0002/stage1_configs.json")
    assert len(c) == 18 and [x[1] for x in c][:2] == ["REF", "BASE"]
    assert c[0][2][fs.IDX["zero_vol_mode"]] == 0 and c[1][2][fs.IDX["zero_vol_mode"]] == 1
    b = c[1][2]
    for k, d in ((16, 1), (17, 2)):
        diff = np.flatnonzero(~((c[k][2] == b) | (np.isnan(c[k][2]) & np.isnan(b))))
        assert [fs.PARAM_NAMES[i] for i in diff] == ["direction"] and c[k][2][fs.IDX["direction"]] == d
    for _, _, v in c[2:16]:
        for n, (lo, hi, kind) in fs.BOUNDS.items():
            x = v[fs.IDX[n]]
            assert lo - 1e-9 <= x <= hi + 1e-9 or n in ("ema_slow",)
            if kind != "f":
                assert x == round(x)
        assert v[fs.IDX["ema_fast"]] < v[fs.IDX["ema_slow"]]
    again = configs.build_configs()
    assert all(np.array_equal(a[1], b_[2], equal_nan=True) for a, b_ in zip(again, c))   # deterministic


def _pick_rows(pair, k):
    sp = pd.read_parquet(SPL)
    sp = sp[sp.eligible & (sp.pair == pair)]
    return sp.groupby("stem").head(k).to_dict("records")


@pytest.mark.parametrize("pair", ["1W-1D", "4H-1H", "1D-4H", "1H-5m", "1D-15m"])
def test_truncated_window_is_exactly_the_prefix(pair):
    """Train window: loaded bars all < train end; entry bars == full entry bars [0, i_train_end); and trades that
    finished before the cut are identical to those of an untruncated run (no information from the future)."""
    cfgs = configs.load_configs("runs/P1-0002/stage1_configs.json")
    cfgs = [cfgs[1], cfgs[5], cfgs[9]]
    for sp in _pick_rows(pair, 2)[:3]:
        ix = data.load_index(sp["stem"])
        row = ix.iloc[sp["row"]]
        p = pr.PAIRS[pair]
        full = data.row_arrays(sp["stem"], row)
        e_full, s_full = pr.build_pair(full, sp["stem"], row.region, row.asset_class, p)
        cut = data.row_arrays(sp["stem"], row, sp["t_train_end"])
        assert cut[0].max() < sp["t_train_end"]
        e, s = pr.build_pair(cut, sp["stem"], row.region, row.asset_class, p)
        hi = sp["i_train_end"]
        assert len(e) == hi and (e.ts == e_full.ts[:hi]).all() and (e.c == e_full.c[:hi]).all()
        # signal bars visible to any train entry bar are identical
        vis_f, vis_c = rs.visibility_ts(s_full.close_ts), rs.visibility_ts(s.close_ts)
        jf, jc = fs._j_map(vis_f, e.ts), fs._j_map(vis_c, e.ts)
        assert (jf == jc).all()
        ok = jc >= 0
        assert (s.c[jc[ok]] == s_full.c[jc[ok]]).all() and (s.h[jc[ok]] == s_full.h[jc[ok]]).all()
        prof = (0.25, 0.28, 0.58)
        def mk(E, S_, n):
            return fs.Series(E.ts[:n], E.o[:n], E.h[:n], E.l[:n], E.c[:n], E.v[:n],
                             (rs.visibility_ts(S_.close_ts), S_.o, S_.h, S_.l, S_.c), 0.01, prof)
        Sc, Sf = mk(e, s, hi), mk(e_full, s_full, len(e_full))
        for _, _, v in cfgs:
            tc = Sc.run(v)
            tf_ = Sf.run(v)
            tf_ = tf_[tf_[:, 2] < hi] if len(tf_) else tf_
            assert tc.shape == tf_.shape and np.array_equal(tc, tf_, equal_nan=True)


def test_stage_runner_guard(tmp_path):
    """small real train + validation run: loaded timestamps never reach the window end, trades obey windows,
    embargo, and the validation window never contains an entry before boundary + 1 signal bar."""
    for window in ("train", "validation"):
        out = tmp_path / window
        run_stage.main(["--window", window, "--pairs", "1W-1D", "1D-1H", "1H-5m", "--limit", "2", "--out", str(out),
                        "--jobs", "2", "--max-configs", "4"])
        meta = json.loads((out / "run_meta.json").read_text())
        assert meta["series_pairs_failed"] == 0 and meta["max_loaded_ts_le_window_end"]
        cells = pd.read_parquet(out / "cells.parquet", columns=["max_loaded_ts", "window_end_ts", "window_start_ts",
                                                                "pair", "stem", "series_row", "window"])
        assert (cells.max_loaded_ts < cells.window_end_ts).all() and len(cells) == meta["cells_run"] > 0
        spl = pd.read_parquet(SPL).set_index(["stem", "row", "pair"])
        for f in (out / "trades").rglob("*.parquet"):
            pair = f.parent.parent.name.split("=")[1]
            t = pd.read_parquet(f, columns=["series_row", "entry_idx", "exit_idx", "entry_ts", "exit_ts"])
            stem = f.name.split("-", 1)[1].rsplit("-", 1)[0]
            for r, g in t.groupby("series_row"):
                s = spl.loc[(stem, r, pair)]
                if window == "train":
                    assert g.entry_idx.min() >= s.i_warm and g.entry_idx.max() < s.i_train_end
                    assert g.exit_ts.max() < s.t_train_end
                else:
                    assert g.entry_idx.min() >= s.i_train_end and g.entry_idx.max() < s.i_val_end
                    assert g.entry_ts.min() >= s.t_train_end_embargo_until and g.exit_ts.max() < s.t_val_end
