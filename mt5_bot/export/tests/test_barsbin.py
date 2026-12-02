# -*- coding: utf-8 -*-
"""Tests for barsbin.py (reader + reference writer of the MQL5 .bars format)."""
import gzip
import os
import struct
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import barsbin  # noqa: E402

T2019 = 1546300800            # 2019-01-01 00:00:00 UTC
DAY = 86400


def make_bars(times, closes, point, digits, spread_extra=0):
    """Deterministic OHLC from a list of closes, every price a multiple of `point`."""
    closes = np.asarray(closes, dtype=np.float64)
    opens = np.concatenate([[closes[0]], closes[:-1]])
    high = np.maximum(opens, closes) + 3 * point
    low = np.minimum(opens, closes) - 2 * point
    n = len(closes)
    return {"time": np.asarray(times, dtype=np.int64),
            "open": np.round(opens, digits), "high": np.round(high, digits),
            "low": np.round(low, digits), "close": np.round(closes, digits),
            "tick_volume": np.arange(n, dtype=np.int64) + 10,
            "spread": (np.arange(n) % 7 + spread_extra).astype(np.int32),
            "real_volume": np.arange(n, dtype=np.int64) * 3}


def roundtrip(tmp_path, arrays, point, digits, name="x.bars", **kw):
    p = str(tmp_path / name)
    enc = barsbin.write_bars_bin(p, arrays, point, digits, **kw)
    return barsbin.load_bars_bin(p), enc, p


def assert_same(got, arrays, digits):
    assert got["time"].dtype == np.int64
    assert np.array_equal(got["time"], arrays["time"])
    for k in ("open", "high", "low", "close"):
        assert got[k].dtype == np.float64
        assert np.array_equal(got[k], np.round(arrays[k], digits)), k
    assert np.array_equal(got["tick_volume"], arrays["tick_volume"])
    assert got["spread"].dtype == np.int32
    assert np.array_equal(got["spread"], arrays["spread"])
    assert np.array_equal(got["real_volume"], arrays["real_volume"])


@pytest.mark.parametrize("name,point,digits,start,step", [
    ("fx5", 0.00001, 5, 1.08123, 0.00007),
    ("jpy3", 0.001, 3, 150.123, 0.013),
    ("index_quarter", 0.25, 2, 18000.25, 1.75),
    ("crypto", 0.01, 2, 60000.12, 12.34),
    ("negative_oil", 0.01, 2, 5.0, -0.97),
])
def test_integer_encoding_roundtrip(tmp_path, name, point, digits, start, step):
    n = 50
    closes = np.round(start + step * np.arange(n), digits)
    arrays = make_bars(T2019 + 60 * np.arange(n), closes, point, digits)
    got, enc, _ = roundtrip(tmp_path, arrays, point, digits)
    assert enc == [1]
    assert_same(got, arrays, digits)
    assert got["meta"]["point"] == point and got["meta"]["digits"] == digits
    assert got["meta"]["n"] == n and got["meta"]["blocks"] == 1


def test_negative_prices_really_negative(tmp_path):
    closes = np.round(np.linspace(3.0, -37.63, 40), 2)
    arrays = make_bars(T2019 + 60 * np.arange(40), closes, 0.01, 2)
    assert arrays["close"].min() < 0
    got, enc, _ = roundtrip(tmp_path, arrays, 0.01, 2)
    assert enc == [1]
    assert_same(got, arrays, 2)


def test_fallback_to_float_encoding(tmp_path):
    n = 30
    closes = 1.2345678 + 0.0000123 * np.arange(n)       # not multiples of point 1e-5
    arrays = make_bars(T2019 + 60 * np.arange(n), closes, 0.00001, 7)
    got, enc, _ = roundtrip(tmp_path, arrays, 0.00001, 7)
    assert enc == [2]
    assert_same(got, arrays, 7)
    assert np.array_equal(got["close"], arrays["close"])      # raw doubles, bit exact


def test_fallback_when_point_is_zero_or_delta_too_big(tmp_path):
    arrays = make_bars(T2019 + 60 * np.arange(5), [1.0, 2.0, 3.0, 4.0, 5.0], 0.5, 1)
    got, enc, _ = roundtrip(tmp_path, arrays, 0.0, 1, name="p0.bars")
    assert enc == [2] and np.array_equal(got["close"], arrays["close"])
    # |pts| < 2e9 is fine for each price but the delta between two bars overflows int32
    big = {"time": T2019 + 60 * np.arange(3), "open": np.array([1.9e9, -1.9e9, 1.9e9]),
           "high": np.array([1.9e9, -1.9e9, 1.9e9]), "low": np.array([1.9e9, -1.9e9, 1.9e9]),
           "close": np.array([1.9e9, -1.9e9, 1.9e9])}
    got, enc, _ = roundtrip(tmp_path, big, 1.0, 0, name="big.bars")
    assert enc == [2] and np.array_equal(got["close"], big["close"])
    # price/point >= 2e9 -> float
    huge = {"time": T2019 + 60 * np.arange(2), "open": np.array([3e9, 3e9]), "high": np.array([3e9, 3e9]),
            "low": np.array([3e9, 3e9]), "close": np.array([3e9, 3e9])}
    got, enc, _ = roundtrip(tmp_path, huge, 1.0, 0, name="huge.bars")
    assert enc == [2]


def test_multi_year_blocks_mixed_encodings(tmp_path):
    # 2019 integer block, 2020 contains an off-grid price (float block), 2021 integer block
    t19 = T2019 + 3600 * np.arange(10)
    t20 = T2019 + 365 * DAY + 3600 * np.arange(10)
    t21 = T2019 + 731 * DAY + 3600 * np.arange(10)
    times = np.concatenate([t19, t20, t21])
    closes = np.round(1.1 + 0.0004 * np.arange(30), 5)
    arrays = make_bars(times, closes, 0.00001, 5)
    arrays["close"][15] += 0.000003            # off the 1e-5 grid, inside the 2020 block
    arrays["high"][15] = max(arrays["high"][15], arrays["close"][15])
    got, enc, _ = roundtrip(tmp_path, arrays, 0.00001, 5)
    assert enc == [1, 2, 1]
    assert got["meta"]["blocks"] == 3 and got["meta"]["block_n"] == [10, 10, 10]
    assert got["meta"]["encodings"] == [1, 2, 1]
    assert np.array_equal(got["time"], times)
    assert np.array_equal(got["close"][:10], np.round(arrays["close"][:10], 5))
    assert got["close"][15] == arrays["close"][15]               # exact double kept


def test_single_block_when_block_years_false(tmp_path):
    times = np.concatenate([T2019 + 3600 * np.arange(5), T2019 + 400 * DAY + 3600 * np.arange(5)])
    arrays = make_bars(times, np.round(100 + 0.5 * np.arange(10), 2), 0.01, 2)
    got, enc, _ = roundtrip(tmp_path, arrays, 0.01, 2, block_years=False)
    assert enc == [1] and got["meta"]["blocks"] == 1
    assert_same(got, arrays, 2)


def test_gz_and_plain_identical(tmp_path):
    arrays = make_bars(T2019 + 60 * np.arange(200), np.round(1.0 + 0.0001 * np.arange(200), 4), 0.0001, 4)
    plain, _, p1 = roundtrip(tmp_path, arrays, 0.0001, 4, name="a.bars")
    gz, _, p2 = roundtrip(tmp_path, arrays, 0.0001, 4, name="a.bars.gz")
    with gzip.open(p2, "rb") as f:
        assert f.read() == open(p1, "rb").read()
    for k in ("time", "open", "high", "low", "close", "tick_volume", "spread", "real_volume"):
        assert np.array_equal(plain[k], gz[k])


def test_hand_packed_file_matches_documented_layout(tmp_path):
    """Build a file byte by byte from the spec (not with the writer) and read it back."""
    point, digits = 0.01, 2
    t = [1000, 1060, 1180]
    open_pts = [10000, 10010, 10005]
    close_pts = [10010, 10005, 10020]
    high_pts = [10012, 10015, 10021]
    low_pts = [9999, 10001, 10000]
    b = struct.pack("<iiiid", 0x3142354D, 1, 3, digits, point)
    b += struct.pack("<3q", t[0], t[1] - t[0], t[2] - t[1])
    b += struct.pack("<3i", open_pts[0], open_pts[1] - close_pts[0], open_pts[2] - close_pts[1])
    b += struct.pack("<3i", *[h - o for h, o in zip(high_pts, open_pts)])
    b += struct.pack("<3i", *[l - o for l, o in zip(low_pts, open_pts)])
    b += struct.pack("<3i", *[c - o for c, o in zip(close_pts, open_pts)])
    b += struct.pack("<3q", 5, 6, 7) + struct.pack("<3i", 11, 12, 13) + struct.pack("<3q", 0, 0, 9)
    assert b[:4] == b"M5B1"
    p = tmp_path / "hand.bars"
    p.write_bytes(b)
    got = barsbin.load_bars_bin(str(p))
    assert got["time"].tolist() == t
    assert got["open"].tolist() == [100.00, 100.10, 100.05]
    assert got["high"].tolist() == [100.12, 100.15, 100.21]
    assert got["low"].tolist() == [99.99, 100.01, 100.00]
    assert got["close"].tolist() == [100.10, 100.05, 100.20]
    assert got["tick_volume"].tolist() == [5, 6, 7]
    assert got["spread"].tolist() == [11, 12, 13]
    assert got["real_volume"].tolist() == [0, 0, 9]
    # the writer must produce exactly these bytes
    arrays = {"time": t, "open": [x * point for x in open_pts], "high": [x * point for x in high_pts],
              "low": [x * point for x in low_pts], "close": [x * point for x in close_pts],
              "tick_volume": [5, 6, 7], "spread": [11, 12, 13], "real_volume": [0, 0, 9]}
    q = tmp_path / "w.bars"
    barsbin.write_bars_bin(str(q), arrays, point, digits)
    assert q.read_bytes() == b


def _good_file(tmp_path, name="g.bars"):
    arrays = make_bars(T2019 + 60 * np.arange(20), np.round(1.0 + 0.001 * np.arange(20), 3), 0.001, 3)
    p = str(tmp_path / name)
    barsbin.write_bars_bin(p, arrays, 0.001, 3)
    return p, open(p, "rb").read()


def _bad(tmp_path, data, pattern, name="bad.bars"):
    p = tmp_path / name
    p.write_bytes(data)
    with pytest.raises(ValueError, match=pattern):
        barsbin.load_bars_bin(str(p))


def test_corrupted_files_raise_valueerror(tmp_path):
    _, good = _good_file(tmp_path)
    _bad(tmp_path, b"", "empty")
    _bad(tmp_path, b"XXXX" + good[4:], "block 0: bad magic")
    _bad(tmp_path, good[:-5], "block 0: file truncated")
    _bad(tmp_path, good[:10], "block 0: truncated header")
    _bad(tmp_path, good + b"\x00" * 7, "block 1: truncated header")
    _bad(tmp_path, good + good, "block 1: time not strictly increasing across blocks")
    enc = bytearray(good)
    enc[4:8] = struct.pack("<i", 7)
    _bad(tmp_path, bytes(enc), "block 0: unknown encoding 7")
    cnt = bytearray(good)
    cnt[8:12] = struct.pack("<i", 0)
    _bad(tmp_path, bytes(cnt), "block 0: implausible bar count")
    pt = bytearray(good)
    pt[16:24] = struct.pack("<d", 0.0)
    _bad(tmp_path, bytes(pt), "block 0: encoding 1 needs a positive finite point")


def test_time_and_ohlc_violations_raise(tmp_path):
    arrays = make_bars(T2019 + 60 * np.arange(5), [1.0, 1.1, 1.2, 1.3, 1.4], 0.1, 1)
    # time going backwards (delta <= 0 inside a block)
    bad_t = dict(arrays)
    bad_t["time"] = arrays["time"].copy()
    bad_t["time"][3] = bad_t["time"][2]
    p = tmp_path / "t.bars"
    barsbin.write_bars_bin(str(p), bad_t, 0.1, 1)
    with pytest.raises(ValueError, match=r"block 0: time not strictly increasing at bar 3"):
        barsbin.load_bars_bin(str(p))
    # high below close
    bad_h = {k: np.array(v, copy=True) for k, v in arrays.items()}
    bad_h["high"][2] = bad_h["close"][2] - 0.1
    p = tmp_path / "h.bars"
    barsbin.write_bars_bin(str(p), bad_h, 0.1, 1)
    with pytest.raises(ValueError, match=r"block 0: inconsistent OHLC at bar 2"):
        barsbin.load_bars_bin(str(p))
    # low above open (float block, bad block is the second one)
    t2 = np.concatenate([arrays["time"], T2019 + 400 * DAY + 60 * np.arange(5)])
    two = make_bars(t2, np.round(np.linspace(1.0, 2.0, 10), 3), 0.001, 3)
    two["low"][7] = two["open"][7] + 0.5
    p = tmp_path / "l.bars"
    barsbin.write_bars_bin(str(p), two, 0.001, 3)
    with pytest.raises(ValueError, match=r"block 1: inconsistent OHLC at bar 2"):
        barsbin.load_bars_bin(str(p))
    # NaN in a float block counts as inconsistent
    nan = make_bars(T2019 + 60 * np.arange(3), [1.0, 2.0, 3.0], 0.5, 1)
    nan["close"][1] = np.nan
    p = tmp_path / "n.bars"
    assert barsbin.write_bars_bin(str(p), nan, 0.5, 1) == [2]
    with pytest.raises(ValueError, match="block 0"):
        barsbin.load_bars_bin(str(p))


def test_gz_corruption_raises_oserror_family_or_valueerror(tmp_path):
    p, good = _good_file(tmp_path, "c.bars")
    gzp = tmp_path / "c.bars.gz"
    gzp.write_bytes(gzip.compress(good[:30]))
    with pytest.raises(ValueError):
        barsbin.load_bars_bin(str(gzp))


def test_fnv1a32_known_vectors():
    assert barsbin.fnv1a32("") == 0x811C9DC5
    assert barsbin.fnv1a32("a") == 0xE40C292C
    assert barsbin.fnv1a32("foobar") == 0xBF9CF968


def test_safe_file_names():
    assert barsbin.safe_bars_file_name("EURUSD") == "EURUSD"
    assert barsbin.safe_bars_file_name("EURUSD.a") == "EURUSD.a"
    assert barsbin.safe_bars_file_name("US500-Cash_x") == "US500-Cash_x"
    s = barsbin.safe_bars_file_name("BRK.B#")
    assert s == "BRK.B_~%08x" % barsbin.fnv1a32("BRK.B#")
    assert barsbin.safe_bars_file_name("A B").startswith("A_B~")
    assert barsbin.safe_bars_file_name("XYZ.").startswith("XYZ.~")
    assert barsbin.safe_bars_file_name("CON").startswith("CON~")
    assert barsbin.safe_bars_file_name("lpt3.x").startswith("lpt3.x~")
    assert barsbin.safe_bars_file_name("EURUSD", force_hash=True) == "EURUSD~%08x" % barsbin.fnv1a32("EURUSD")
    assert barsbin.safe_bars_file_name("") .startswith("_~")
