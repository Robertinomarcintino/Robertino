import numpy as np
import pytest

from pipe import data, resample as rs, pairs as pr
from sim import fastsim as fs

CASES = [("data-3", "currencies", 1), ("data-6", "nasdaq stocks", 2), ("data-3", "cryptocurrencies", 0),
         ("data-4", "currencies", 1), ("data-4", "indices", 1), ("h_us_txt", "nyse stocks", 2),
         ("data-4", "cryptocurrencies", 0), ("data-5", "currencies", 1), ("data", "nasdaq stocks", 2),
         ("data-5", "indices", 0), ("data", "nyse etfs", 1)]


def _pick(stem, ac, k):
    ix = data.load_index(stem)
    g = ix[(ix.asset_class == ac)]
    g = g[(g.end - g.start) > 400].iloc[k]
    return g, data.row_arrays(stem, g)


def _targets(stem):
    return {"data-3": ["1W"], "data-6": ["1W"], "data-4": ["4H", "1D"], "h_us_txt": ["4H", "1D"],
            "data-5": ["15m", "1H", "4H", "1D"], "data": ["15m", "1H", "4H", "1D"]}[stem]


@pytest.mark.parametrize("stem,ac,k", CASES)
def test_resample_exact(stem, ac, k):
    row, a = _pick(stem, ac, k)
    ts, o, h, l, c, v = a
    sess = rs.is_session(row.region, row.asset_class)
    for tf in _targets(stem):
        b = rs.resample(ts, o, h, l, c, v, data.STEM_NS[stem], tf, sess, rs.is_crypto(row.asset_class))
        n = len(ts)
        # bar counts conserved, partition of the source, nothing invented
        assert b.i0[0] == 0 and b.i1[-1] == n
        assert (b.i0[1:] == b.i1[:-1]).all()
        assert (b.i1 - b.i0).sum() == n and (b.i1 > b.i0).all()
        assert (np.diff(b.ts) > 0).all() and (np.diff(b.close_ts) > 0).all()
        for g in np.unique(np.r_[0, len(b) // 2, len(b) - 1, np.random.default_rng(0).integers(0, len(b), 200)]):
            s, e = b.i0[g], b.i1[g]
            assert b.o[g] == o[s] and b.c[g] == c[e - 1]
            assert b.h[g] == h[s:e].max() and b.l[g] == l[s:e].min()
            assert np.isclose(b.v[g], v[s:e].sum())
            assert b.close_ts[g] == ts[e - 1] + data.STEM_NS[stem]
            assert b.ts[g] <= ts[s] and ts[e - 1] < b.ts[g] + rs.TF_NS[tf] + 1
        # every constituent lies in its bin
        full = np.arange(len(b))
        assert (np.repeat(b.ts, b.i1 - b.i0) <= ts).all()
        assert (b.h >= b.l).all() and (b.h >= np.maximum(b.o, b.c) - 1e-9).all()
        if tf == "1W":
            wd = (b.ts // rs.DAY + 3) % 7
            assert ((wd == 0) | (wd >= 5)).all()   # Monday, or a Sat/Sun first bar joined to the next week
        if tf == "1D":
            assert (b.ts % rs.DAY == 0).all()
        if tf in ("4H", "15m", "1H") and sess:   # first bin of each day starts at that day's first bar
            d = ts // rs.DAY
            first = np.r_[True, d[1:] != d[:-1]]
            assert np.isin(ts[first], b.ts).all()
        if tf in ("4H", "15m", "1H") and not sess:
            assert (b.ts % rs.TF_NS[tf] == 0).all()


def test_native_passthrough():
    row, a = _pick("data-4", "currencies", 1)
    b = rs.resample(*a, data.STEM_NS["data-4"], "1H", False)
    assert (b.ts == a[0]).all() and (b.c == a[4]).all()


def test_visibility_matches_close_time():
    row, a = _pick("data-4", "currencies", 1)
    sess = False
    e, s = pr.build_pair(a, "data-4", row.region, row.asset_class, pr.PAIRS["1D-1H"])
    vis = rs.visibility_ts(s.close_ts)
    j = fs._j_map(vis, e.ts)
    ok = j >= 0
    assert (s.close_ts[j[ok]] <= e.ts[ok]).all()           # visible bar already closed at the entry open
    nxt = np.minimum(j + 1, len(s) - 1)
    assert not ((s.close_ts[nxt[ok]] <= e.ts[ok]) & (j[ok] + 1 < len(s))).any()   # and it is the latest such bar
