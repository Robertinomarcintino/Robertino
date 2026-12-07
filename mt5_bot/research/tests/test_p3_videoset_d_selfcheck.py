# -*- coding: utf-8 -*-
"""Tests of the on-chart self-check builder (check sums, appended Pine text, guards). Hand-made arrays only; one smoke test on the held candles (skipped when absent)."""
import math
import re

import numpy as np
import pytest

from research.p3_videoset_d import selfcheck as SC
from research.p3_videoset_d import tv_candles
from research.p3_videoset_d.seal_cut import SEALED_START_MS


def fake_bars(n=600):
    i = np.arange(n, dtype=np.float64)
    c = 1.1 + 0.05 * np.sin(i / 17.0)
    return {"t": (1_000_000_000 + 86400 * np.arange(n)).astype(np.int64), "o": c - 0.001, "h": c + 0.004, "l": c - 0.004, "c": c, "v": np.floor(1000 + 50 * np.cos(i / 5.0))}


def slow_acc(series, scales):
    """Independent pure-Python reference of the definition."""
    K, n = len(series), len(series[0])
    B = (n + 255) // 256
    out = [[0.0] * B for _ in range(K)]
    for k in range(K):
        for i in range(n):
            v = float(series[k][i])
            w = float((i % 89) + 1)
            h = 987654321.0 * w if v != v else math.floor(v * scales[k] + 0.5) * w
            out[k][i // 256] += h
    return np.array(out)


def keys_of(n=600):
    i = np.arange(n, dtype=np.float64)
    line = 1.1 + 0.03 * np.cos(i / 9.0)
    line[:7] = np.nan
    ev = (np.arange(n) % 13 == 4).astype(float)
    side = np.where(np.sin(i / 20.0) > 0, 1.0, -1.0)
    return [{"name": "line", "kind": "line", "expr": "ma", "series": line}, {"name": "ev", "kind": "event", "expr": SC.event_expr("crossed", "event"), "series": ev},
            {"name": "side", "kind": "side", "expr": "dir", "series": side}]


FAKE_SRC = '//@version=5\nindicator("fake", overlay = true)\nma = ta.sma(close, 5)\ncrossed = ta.crossover(close, ma)\ndir = close > ma ? 1 : -1\nplot(ma)\n'


def make(version=5, keys=None, bars=None, label="fake EURUSD 1D"):
    bars = bars or fake_bars()
    chk = SC.prepare_check(bars, keys or keys_of(len(bars["t"])))
    blk = SC.render_block(version, label, chk["names"], chk["exprs"], chk["scales"], chk["acc"], chk["n"], chk["t0_ms"])
    return bars, chk, blk


# ---------------------------------------------------------------------------------------------------------------------------------------------------- check sums
def test_sums_match_slow_reference():
    bars = fake_bars(700)
    ks = keys_of(700)
    series = [bars[c] for c in "ohlcv"] + [k["series"] for k in ks]
    scales = [SC.choose_scale(s) for s in series]
    assert np.array_equal(SC.check_sums(series, scales), slow_acc(series, scales))


def test_block_count():
    assert SC.block_count(256) == 1 and SC.block_count(257) == 2 and SC.block_count(6715) == 27


def test_one_changed_value_changes_exactly_its_block():
    n = 700
    base = 1.1 + 0.01 * np.sin(np.arange(n) / 7.0)
    a = SC.check_sums([base], [1e7])
    for i in (0, 255, 256, 300, 699):
        m = base.copy()
        m[i] += 1e-6
        d = SC.compare_acc(SC.check_sums([m], [1e7]), a)
        assert d and d[0][0] == 0 and d[0][1] == i // 256
        b2 = SC.check_sums([m], [1e7])
        assert np.count_nonzero(b2 != a) == 1


def test_value_below_the_resolution_is_not_seen():
    base = 1.1 + 0.01 * np.sin(np.arange(300) / 7.0)
    m = base.copy()
    m[10] += 1e-10
    assert SC.compare_acc(SC.check_sums([m], [1e7]), SC.check_sums([base], [1e7])) == []


def test_empty_value_moved_one_bar_detected():
    n = 300
    a = np.full(n, 2.5)
    a[100] = np.nan
    b = np.full(n, 2.5)
    b[101] = np.nan
    assert SC.compare_acc(SC.check_sums([b], [10.0]), SC.check_sums([a], [10.0]))[0][1] == 0
    # across a block border: the first differing block is the earlier one
    a2 = np.full(n, 2.5)
    a2[255] = np.nan
    b2 = np.full(n, 2.5)
    b2[256] = np.nan
    d = SC.compare_acc(SC.check_sums([b2], [10.0]), SC.check_sums([a2], [10.0]))
    assert d[0][1] == 0


def test_empty_vs_value_differs():
    a = np.full(50, 3.0)
    b = a.copy()
    b[5] = np.nan
    assert SC.compare_acc(SC.check_sums([b], [1.0]), SC.check_sums([a], [1.0]))


def test_event_moved_one_bar_detected():
    ev = np.zeros(400)
    ev[50] = 1.0
    mv = np.zeros(400)
    mv[51] = 1.0
    d = SC.compare_acc(SC.check_sums([mv], [1.0]), SC.check_sums([ev], [1.0]))
    assert d and d[0][1] == 0
    ev2 = np.zeros(400)
    ev2[300] = 1.0
    mv2 = np.zeros(400)
    mv2[301] = 1.0
    assert SC.compare_acc(SC.check_sums([mv2], [1.0]), SC.check_sums([ev2], [1.0]))[0][1] == 1


def test_weights_make_equal_weight_swaps_visible():
    # two events swap places 89 bars apart would have the same weight; 88 apart do not
    a = np.zeros(300)
    a[10] = 1.0
    b = np.zeros(300)
    b[11] = 1.0
    assert SC.compare_acc(SC.check_sums([b], [1.0]), SC.check_sums([a], [1.0]))


def test_bool_array_counts_as_one_zero():
    b = np.array([True, False, True] * 100)
    f = b.astype(float)
    assert np.array_equal(SC.check_sums([b], [1.0]), SC.check_sums([f], [1.0]))


def test_compare_acc_nan_counts_as_different_and_table_summary():
    a = np.zeros((7, 3))
    e = np.zeros((7, 3))
    a[2, 1] = np.nan
    a[6, 2] = 5.0
    d = SC.compare_acc(a, e)
    assert [x[0] for x in d] == [2, 6] and d[0][1] == 1 and d[1][1] == 2
    s = SC.table_summary(d, ["n%d" % i for i in range(7)])
    assert s["candle_bad"] == 1 and s["value_bad"] == 1 and not s["all_identical"] and not s["candles_ok"]
    assert SC.table_summary([], ["x"] * 7)["all_identical"]


# ---------------------------------------------------------------------------------------------------------------------------------------------------- scale rule
def test_scale_integers_is_one():
    assert SC.choose_scale([0.0, 1.0, -1.0, np.nan, 3.0]) == 1.0
    assert SC.choose_scale([12345.0, 99999.0]) == 1.0


@pytest.mark.parametrize("vals,expected", [([1.1759, 1.2], 1e7), ([0.5, 0.25], 1e8), ([123.456], 1e5), ([99999.9], 1e3), ([1000.5], 1e4), ([0.00001234], 1e8), ([-2.5, 1.0], 1e7),
                                           ([123456789.5], 1.0), ([1e10 + 0.5], 1.0), ([10.0, 0.5], 1e7), ([1.0, 0.5], 1e8)])
def test_scale_cases(vals, expected):
    assert SC.choose_scale(vals) == expected


def test_scale_empty_zero_and_limits():
    assert SC.choose_scale([np.nan, np.nan]) == 1.0
    assert SC.choose_scale([0.0, 0.0]) == 1.0
    assert SC.choose_scale([0.0, 0.5]) == 1e8
    with pytest.raises(ValueError):
        SC.choose_scale([1.0, np.inf])
    with pytest.raises(ValueError):
        SC.choose_scale([1e12 + 0.5])


def test_scale_is_a_power_of_ten_float():
    s = SC.choose_scale([3.3])
    assert isinstance(s, float) and SC.fmt_num(s) == "10000000.0"


def test_tie_rule_moves_the_scale_off_a_halfway_value():
    # 1.15186725 * 1e7 = 11518672.5: exactly halfway, floor(x + 0.5) would depend on the last bit of the float. The scale steps to 7e6 (8063070.75, a quarter away from the boundary).
    vals = [1.15186725, 1.2, np.nan]
    assert SC.tie_margin(vals, 1e7) < SC.TIE_EPS
    s = SC.choose_scale(vals)
    assert s == 7e6 and SC.fmt_num(s) == "7000000.0"
    assert SC.tie_margin(vals, s) >= SC.TIE_EPS
    # both floating-point neighbours of the halfway value now give the same check term
    lo, hi = np.nextafter(1.15186725, 0.0), np.nextafter(1.15186725, 2.0)
    assert SC.bar_terms([lo], s)[0] == SC.bar_terms([hi], s)[0] == SC.bar_terms([1.15186725], s)[0]
    assert SC.bar_terms([lo], 1e7)[0] != SC.bar_terms([hi], 1e7)[0]


def test_tie_margin_values():
    assert SC.tie_margin([np.nan], 10.0) == 0.5
    assert SC.tie_margin([2.0, 3.0], 1.0) == 0.5
    assert abs(SC.tie_margin([0.25], 1.0) - 0.25) < 1e-15
    assert SC.tie_margin([0.5], 1.0) == 0.0


def test_tie_rule_leaves_other_scales_alone():
    assert SC.choose_scale([1.1759, 1.20003]) == 1e7           # no value near a boundary
    assert SC.choose_scale([2.0, 5.0, np.nan]) == 1.0          # whole numbers stay at 1


def test_fmt_num_no_exponent():
    for x in (1e16, 1.5e20, 123456789012.0, 0.0, -3.0, 2.0 ** 60):
        t = SC.fmt_num(x)
        assert "e" not in t.lower() and float(t) == x and "." in t
    assert SC.fmt_num(12345678.0) == "12345678.0"


# ---------------------------------------------------------------------------------------------------------------------------------------------------- generated block
def test_block_counts_and_expectation_numbers_v5():
    bars, chk, blk = make(5)
    K, B = 8, 3
    assert blk["K"] == K and blk["B"] == B
    text = "\n".join(blk["lines"])
    assert "var int zzsc_B = 3" in text and "var int zzsc_K = 8" in text and "array.new_float(24, 0.0)" in text and "array.new_int(3, 0)" in text
    assert "zzsc_n == 600" in text and "zzsc_t0 == %d" % (1_000_000_000 * 1000) in text and "expected 600" in text
    assert "ALL 3 VALUES IDENTICAL" in text and "of 3 VALUES DIFFERENT" in text
    nums = 0
    for ln in blk["lines"]:
        m = re.match(r"    array\.concat\(zzsc_exp, array\.from\((.*)\)\)$", ln)
        if m:
            nums += len(m.group(1).split(", "))
    assert nums == K * B
    sc = sum(len(re.match(r"    array\.concat\(zzsc_scale, array\.from\((.*)\)\)$", l).group(1).split(", ")) for l in blk["lines"] if "zzsc_scale, array.from" in l)
    nm = sum(len(re.match(r"    array\.concat\(zzsc_name, array\.from\((.*)\)\)$", l).group(1).split(", ")) for l in blk["lines"] if "zzsc_name, array.from" in l)
    assert sc == K and nm == K
    assert len([l for l in blk["lines"] if re.match(r"zzsc_add\(\d+, ", l)]) == K
    assert "float zzsc_v5 = ma" in text and "float zzsc_v6 = ((crossed) ? 1 : 0)" in text and "float zzsc_v0 = open" in text and "float zzsc_v4 = volume" in text
    assert "time < %d" % SEALED_START_MS in text
    assert blk["lines"][0].startswith("// ===== self-check, added lines")


def test_expectation_values_are_the_acc_in_key_major_order():
    bars, chk, blk = make(5)
    got = []
    for ln in blk["lines"]:
        m = re.match(r"    array\.concat\(zzsc_exp, array\.from\((.*)\)\)$", ln)
        if m:
            got += [float(x) for x in m.group(1).split(", ")]
    assert np.array_equal(np.array(got), chk["acc"].reshape(-1))


def test_chunking_with_many_blocks_keeps_order_and_limits():
    n = 80000
    i = np.arange(n, dtype=np.float64)
    bars = {"t": (1_000_000_000 + 60 * np.arange(n)).astype(np.int64), "o": 1 + 0 * i, "h": 1 + 0 * i, "l": 1 + 0 * i, "c": 1.1 + 0.1 * np.sin(i / 50), "v": 1 + 0 * i}
    ks = [{"name": "x", "kind": "line", "expr": "x", "series": np.cos(i / 31.0)}]
    bars2, chk, blk = make(5, ks, bars)
    assert max(len(l) for l in blk["lines"]) <= SC.MAX_LINE
    got = []
    for ln in blk["lines"]:
        m = re.match(r"    array\.concat\(zzsc_exp, array\.from\((.*)\)\)$", ln)
        if m:
            got += [float(x) for x in m.group(1).split(", ")]
    assert np.array_equal(np.array(got), chk["acc"].reshape(-1))


def test_scale_and_name_lines_limits():
    n = 300
    i = np.arange(n, dtype=np.float64)
    ks = [{"name": "k%d" % j, "kind": "line", "expr": "e%d" % j, "series": np.sin(i / (3 + j))} for j in range(30)]
    bars, chk, blk = make(5, ks, fake_bars(n))
    for l in blk["lines"]:
        if "zzsc_scale, array.from" in l:
            assert len(re.match(r".*from\((.*)\)\)$", l).group(1).split(", ")) <= 20
        if "zzsc_name, array.from" in l:
            assert len(re.match(r".*from\((.*)\)\)$", l).group(1).split(", ")) <= 10


def test_v4_wording():
    bars, chk, blk = make(4)
    text = "\n".join(blk["lines"])
    assert "str.tostring" not in text and "math.floor" not in text and "array.from" not in text and "array.concat" not in text
    assert "tostring(" in text and "floor(" in text and text.count("array.push(zzsc_exp, ") == blk["K"] * blk["B"]
    assert text.count("array.push(zzsc_scale, ") == blk["K"] and text.count("array.push(zzsc_name, ") == blk["K"]
    assert "zzsc_add(zzsc_pk, zzsc_pv, zzsc_pu) =>" in text and "float[]" not in text


def test_v5_v6_use_namespaced_wording():
    for v in (5, 6):
        text = "\n".join(make(v)[2]["lines"])
        assert "str.tostring" in text and "math.floor" in text and "array.from" in text


def test_unsupported_versions_refused():
    with pytest.raises(SC.Unsupported):
        make(3)


def test_no_line_longer_than_limit():
    for v in (4, 5, 6):
        for l in make(v)[2]["lines"]:
            assert len(l) <= SC.MAX_LINE


def test_over_long_expression_refused():
    ks = keys_of()
    ks[0]["expr"] = "x" + "+x" * 600
    with pytest.raises(ValueError):
        make(5, ks)


def test_build_id_stable_and_changes_with_expectation():
    _, chk, b1 = make(5)
    _, _, b2 = make(5)
    assert b1["build_id"] == b2["build_id"] and re.fullmatch(r"[0-9a-f]{8}", b1["build_id"])
    acc = chk["acc"].copy()
    acc[6, 1] += 1.0
    b3 = SC.render_block(5, "fake EURUSD 1D", chk["names"], chk["exprs"], chk["scales"], acc, chk["n"], chk["t0_ms"])
    assert b3["build_id"] != b1["build_id"]
    b4 = SC.render_block(5, "other label", chk["names"], chk["exprs"], chk["scales"], chk["acc"], chk["n"], chk["t0_ms"])
    assert b4["build_id"] == b1["build_id"]                      # the label is in the title line, which the id leaves out
    title = [l for l in b1["lines"] if 'table.cell(zzsc_tab, 0, 0, "' in l]
    assert len(title) == 1 and "check %s" % b1["build_id"] in title[0] and "fake EURUSD 1D" in title[0]


def test_build_id_hash_definition():
    import hashlib
    _, _, b = make(6)
    rest = [l for l in b["lines"] if 'table.cell(zzsc_tab, 0, 0, "' not in l]
    assert hashlib.sha256("\n".join(rest).encode()).hexdigest()[:8] == b["build_id"]


def test_label_with_quote_refused():
    with pytest.raises(ValueError):
        make(5, label='bad"label')


def test_nonfinite_and_oversized_keys_left_out():
    ks = keys_of()
    ks.append({"name": "inf", "kind": "line", "expr": "z", "series": np.where(np.arange(600) == 3, np.inf, 1.5)})
    ks.append({"name": "big", "kind": "line", "expr": "z", "series": np.full(600, 1e13 + 0.5)})
    ks.append({"name": "short", "kind": "line", "expr": "z", "series": np.zeros(5)})
    chk = SC.prepare_check(fake_bars(), ks)
    assert [d["name"] for d in chk["dropped"]] == ["inf", "big", "short"]
    assert chk["names"][5:] == ["line", "ev", "side"]


def test_candle_keys_are_first():
    bars, chk, blk = make(5)
    assert chk["names"][:5] == ["__o", "__h", "__l", "__c", "__v"] and chk["scales"][4] == 1.0 and chk["scales"][3] == 1e8 / 10
    assert np.array_equal(chk["acc"][:5], slow_acc([bars[c] for c in "ohlcv"], chk["scales"][:5]))


# ---------------------------------------------------------------------------------------------------------------------------------------------------- source handling
def test_append_keeps_source_bytes_and_line_ends():
    raw = FAKE_SRC.encode()
    _, _, blk = make(5)
    t = SC.append_to_source(raw, blk["lines"])
    assert t.encode().startswith(raw) and "\r" not in t
    raw2 = FAKE_SRC.replace("\n", "\r\n").rstrip("\r\n").encode()                 # CRLF source without a final line end
    t2 = SC.append_to_source(raw2, blk["lines"])
    assert t2.encode().startswith(raw2) and t2.count("\r\n") == t2.count("\n") and t2.endswith("\r\n")
    assert t2.split("\r\n")[len(FAKE_SRC.splitlines())].startswith("// =====")


def test_no_added_plot_in_indicator_copies():
    _, _, blk = make(5)
    assert not [l for l in blk["lines"] if re.match(r"\s*plot\(", l)]


def test_source_gate():
    with pytest.raises(SC.Unsupported):
        SC.source_gate("x", 'study("a")\nplot(close, title = "t")\n', 1)
    with pytest.raises(SC.Unsupported):
        SC.source_gate("ict_turtle", "//@version=5\nindicator('a')\n", 5)
    with pytest.raises(SC.Unsupported):
        SC.source_gate("x", "//@version=5\nindicator('a', calc_bars_count = 2500)\n", 5)
    SC.source_gate("x", "//@version=5\nindicator('a')\n// calc_bars_count = 5\n", 5)


def test_tf_minutes():
    assert SC.tf_minutes_of("1D") == 1440.0 and SC.tf_minutes_of("4H") == 240.0 and SC.tf_minutes_of("15") == 15.0 and SC.tf_minutes_of("1W") == 10080.0


# ---------------------------------------------------------------------------------------------------------------------------------------------------- guards
def test_out_dir_guard_refuses_repository(tmp_path):
    repo = SC.MC.REPO_ROOT
    with pytest.raises(ValueError):
        SC.check_out_dir(repo / "research" / "x", True)
    with pytest.raises(ValueError):
        SC.check_out_dir(repo, True)
    with pytest.raises(ValueError):
        SC.build_all(repo / "research" / "p3_videoset_d" / "tmp_out", only=["nothing"], _allow_any_dir=True, verbose=False)
    with pytest.raises(ValueError):
        SC.check_out_dir(tmp_path)                                # not the private selfcheck folder
    assert SC.check_out_dir(tmp_path, True) == tmp_path
    assert SC.check_out_dir(None) == SC.SELFCHECK_DIR


# ---------------------------------------------------------------------------------------------------------------------------------------------------- probes
def test_probe_plots_and_fb_lines():
    bars = fake_bars()
    c = SC.build_probe("probe_mini", bars, "PEPPERSTONE:EURUSD", "1D")
    lines = c["text"].split("\n")
    assert c["text"].startswith("//@version=6") and 'indicator("self-check probe mini", overlay = true)' in c["text"] and "calc_bars_count" not in c["text"]
    plots = [l for l in lines if l.startswith("plot(")]
    assert plots[:2] == SC.PROBE_PLOTS and len(plots) == 2 + c["blk"]["K"] and len(plots) <= 64
    assert plots[0] == 'plot(zzsc_different >= 0 ? zzsc_different : na, title = "zzsc__different", display = display.data_window)'
    assert plots[1] == 'plot(zzsc_different >= 0 ? zzsc_checked : na, title = "zzsc__checked", display = display.data_window)'
    assert plots[2] == 'plot(zzsc_different >= 0 ? array.get(zzsc_fb, 0) : na, title = "zzsc__fb____o", display = display.data_window)'
    assert plots[-1].endswith('title = "zzsc__fb__atr14", display = display.data_window)')
    assert not [l for l in plots if "barstate.islast" in l]
    assert "var int zzsc_different = -1" in lines and "var int zzsc_checked = 0" in lines and "var int[] zzsc_fb = array.new_int(%d, -1)" % c["blk"]["K"] in lines
    code = "        array.set(zzsc_fb, zzsc_kk, zzsc_fb1 >= 0 ? zzsc_fb1 * 100 + zzsc_lb1 : -1)"
    assert code in lines and "    zzsc_different := zzsc_bad + zzsc_cbad" in lines and "    zzsc_checked := zzsc_n" in lines
    assert lines.index(code) > lines.index("        for zzsc_bb = 0 to zzsc_B - 1") and lines.index(code) < lines.index("        if zzsc_fb1 >= 0")
    assert [l for l in lines if "ta.sma(close, 20)" in l] == ["float zzsc_v5 = ta.sma(close, 20)"]
    assert "ta.atr(14)" in c["text"]


def test_trigger_line_and_loop_wording_in_every_block():
    for v in (4, 5, 6):
        lines = make(v)[2]["lines"]
        assert "if barstate.islast or barstate.islastconfirmedhistory" in lines
        assert not [l for l in lines if l.strip() == "if barstate.islast"]
        i = lines.index("        int zzsc_fb1 = -1")
        assert lines[i:i + 14] == ["        int zzsc_fb1 = -1", "        int zzsc_lb1 = -1", "        int zzsc_nb1 = 0", "        float zzsc_fd1 = 0.0", "        for zzsc_bb = 0 to zzsc_B - 1",
                                   "            float zzsc_dd = array.get(zzsc_acc, zzsc_kk * zzsc_B + zzsc_bb) - array.get(zzsc_exp, zzsc_kk * zzsc_B + zzsc_bb)", "            if zzsc_dd != 0",
                                   "                if zzsc_fb1 < 0", "                    zzsc_fb1 := zzsc_bb", "                    zzsc_fd1 := zzsc_dd", "                zzsc_lb1 := zzsc_bb",
                                   "                zzsc_nb1 := zzsc_nb1 + 1", "        if zzsc_fb1 >= 0", "            if zzsc_kk < 5"]
        assert "            if zzsc_bad + zzsc_cbad <= 24" in lines and "                int zzsc_bl = array.get(zzsc_blk_t, zzsc_lb1)" in lines
        lst = [l for l in lines if l.lstrip().startswith("zzsc_list := ")][0]
        assert '" .. "' in lst and 'of 3 blocks  |  "' in lst and lst.count("(year(") == 2 and lst.count("(month(") == 2 and "(zzsc_nb1)" in lst and lst.endswith('"\\n"')


def test_non_probe_script_has_no_probe_array_but_new_loop():
    text = "\n".join(make(5)[2]["lines"])
    assert not re.search(r"zzsc_fb\b", text) and "fb1 * 100" not in text


def test_probe_variant_keys_added_with_same_expression():
    bars = fake_bars(400)
    c = SC.build_probe("probe_2a", bars, "PEPPERSTONE:EURUSD", "1D")
    names = c["chk"]["names"]
    assert "hi_gap10" in names and "hi_gap10~skipna=True" in names and "hi_gap10~skipna=False" in names
    e = dict(zip(names[5:], c["chk"]["exprs"]))
    assert e["hi_gap10"] == e["hi_gap10~skipna=True"] == "ta.highest(gapc, 10)"
    assert names.index("hi_gap10~skipna=False") == names.index("hi_gap10") + 1 or names.index("hi_gap10~skipna=True") == names.index("hi_gap10") + 1
    assert any(v.startswith("hi_gap10~") for v in c["variants"]) and "hi_gap10" not in c["variants"]
    assert 'title = "zzsc__fb__hi_gap10~skipna=True"' in c["text"]


def test_probe_variant_with_infinite_value_left_out():
    c = SC.build_probe("probe_3", fake_bars(400), "PEPPERSTONE:EURUSD", "1D")
    assert "m_log0~-inf" in [d["name"] for d in c["chk"]["dropped"]] and "m_log0~nan" in c["chk"]["names"]


def test_variants_in_the_python_values_follow_the_variant_functions():
    bars = fake_bars(400)
    c = SC.build_probe("probe_2a", bars, "PEPPERSTONE:EURUSD", "1D")
    from research.p3_videoset_d import probe_spec as PS
    D = PS.derived(SC.probe_series(bars))
    p = [q for q in PS.PROBES if q["key"] == "hma_c14"]
    if not p:
        p = [q for q in PS.PROBES if q["key"] == "hi_gap10"]
    q = p[0]
    ser = {}
    for nm, reading in [(q["key"], None)] + [(q["key"] + "~" + v, v) for v in q["variants"]]:
        ser[nm] = np.asarray((q["fn"] if reading is None else q["variants"][reading])(D), dtype=np.float64)
    allnames = c["chk"]["names"]
    if q["key"] in allnames:
        for nm, s_ in ser.items():
            if nm in allnames:
                k = allnames.index(nm)
                assert np.array_equal(c["chk"]["acc"][k], SC.check_sums([s_], [c["chk"]["scales"][k]])[0])


def test_expect_json_holds_block_times_and_read_report():
    bars = fake_bars(600)
    c = SC.build_probe("probe_mini", bars, "PEPPERSTONE:EURUSD", "1D")
    j = SC.expect_json(c, "PEPPERSTONE:EURUSD", "1D")
    assert j["block_t_ms"] == [int(bars["t"][b * 256]) * 1000 for b in range(3)] and j["K"] == 9
    vals = {"zzsc__different": 1, "zzsc__checked": 600}
    for nm in j["names"]:
        vals["zzsc__fb__" + nm] = -1
    vals["zzsc__fb__rsi14"] = 102
    out = SC.format_read(j, vals)
    assert "rsi14" in out and "DIFFERS in blocks 1..2" in out and "sma20" in out and "identical" in out
    assert SC._utc_day(j["block_t_ms"][1]) in out and SC._utc_day(j["block_t_ms"][2]) in out
    assert "1 of 9 keys differ" in out
    vals["zzsc__fb__atr14"] = 0
    assert "DIFFERS in blocks 0..0" in SC.format_read(j, vals)
    del vals["zzsc__fb__ema20"]
    assert "no value returned" in SC.format_read(j, vals)
    vals["zzsc__checked"] = 599
    assert "DIFFERENT NUMBER OF BARS" in SC.format_read(j, vals)


def test_read_groups_variants_under_base_key():
    j = {"label": "x", "build_id": "abcd1234", "N": 600, "B": 3, "K": 8, "block_t_ms": [0, 86400000, 172800000], "names": ["__o", "__h", "__l", "__c", "__v", "hma", "hma~half=floor", "hma~half=round"],
         "dropped": [], "vsep": "~"}
    vals = {"zzsc__different": 1, "zzsc__checked": 600, "zzsc__fb____o": -1, "zzsc__fb____h": -1, "zzsc__fb____l": -1, "zzsc__fb____c": -1, "zzsc__fb____v": -1,
            "zzsc__fb__hma": 101, "zzsc__fb__hma~half=floor": 101, "zzsc__fb__hma~half=round": -1}
    out = SC.format_read(j, vals)
    assert "platform follows: half=round" in out and out.index("hma~") if "hma~" in out else True
    lines = out.split("\n")
    k = [i for i, l in enumerate(lines) if l.startswith("hma ")][0]
    assert lines[k + 1].strip().startswith("~half=floor") and "DIFFERS in blocks 1..1" in lines[k + 1] and "identical" in lines[k + 2]
    assert "1970-01-02" in out


def test_read_values_command(tmp_path):
    import json
    j = {"label": "x", "build_id": "abcd1234", "N": 6, "B": 1, "K": 5, "block_t_ms": [0], "names": ["__o", "__h", "__l", "__c", "__v"], "dropped": [], "vsep": "~"}
    (tmp_path / "pr__EURUSD_1D.expect.json").write_text(json.dumps(j))
    (tmp_path / "v.json").write_text(json.dumps({"zzsc__different": 0, "zzsc__checked": 6, **{"zzsc__fb__" + n: -1 for n in j["names"]}}))
    out = SC.read_values("pr", tmp_path / "v.json", out_dir=tmp_path)
    assert "0 of 5 keys differ" in out
    with pytest.raises(FileNotFoundError):
        SC.read_values("nope", tmp_path / "v.json", out_dir=tmp_path)


def test_probe_sets_fit_plot_limit_and_split_names():
    names = SC.probe_set_names()
    assert names[-1] == "probe_mini" and "probe_ha" in names
    assert SC.MAX_PROBE_KEYS == 57
    # how many parts a file needs follows from the number of candidate readings in probe_spec at the time; the names must follow probe_parts for every file (checked below)
    assert any(n.startswith("probe_1") for n in names) and any(n.startswith("probe_2") for n in names) and "probe_3" in names
    for no, base in SC.PROBE_NAMES.items():
        parts = len(SC.probe_parts(no))
        assert ([base] if parts == 1 else [base + "abcdefgh"[i] for i in range(parts)]) == [n for n in names if n.startswith(base) and n[len(base):] in ("", "a", "b", "c", "d")]
    for no in SC.PROBE_NAMES:
        for part in SC.probe_parts(no):
            assert sum(len(ks) for _, ks in part) <= 57
    bars = fake_bars()
    for n in names:
        c = SC.build_probe(n, bars, "PEPPERSTONE:EURUSD", "1D")
        assert len([l for l in c["text"].split("\n") if l.startswith("plot(")]) <= 64
        assert c["blk"]["K"] <= 62
        assert max(len(l) for l in c["text"].split("\n")) <= SC.MAX_LINE


def test_probe_plot_limit_enforced():
    with pytest.raises(ValueError):
        SC.probe_plots(["k%d" % i for i in range(63)])


def test_probe_with_more_than_100_blocks_refused():
    with pytest.raises(ValueError):
        n = 256 * 101
        i = np.arange(n, dtype=np.float64)
        bars = {"t": (1_000_000_000 + 60 * np.arange(n)).astype(np.int64), "o": 1 + 0 * i, "h": 1 + 0 * i, "l": 1 + 0 * i, "c": 1.1 + 0.1 * np.sin(i / 50), "v": 1 + 0 * i}
        chk = SC.prepare_check(bars, [])
        SC.render_block(6, "x", chk["names"], [], chk["scales"], chk["acc"], chk["n"], chk["t0_ms"], probe=True)


def test_non_probe_block_has_no_probe_lines():
    text = "\n".join(make(5)[2]["lines"])
    assert not re.search(r"zzsc_fb\b", text) and "zzsc_different" not in text


# ---------------------------------------------------------------------------------------------------------------------------------------------------- smoke on the held candles
@pytest.mark.skipif(("PEPPERSTONE:EURUSD", "1D") not in tv_candles.available(), reason="candle file absent")
def test_smoke_on_held_candles():
    bars = tv_candles.load("PEPPERSTONE:EURUSD", "1D")
    chk = SC.prepare_check(bars, [])
    assert chk["n"] == 6715 and chk["acc"].shape == (5, 27) and chk["t0_ms"] == 915400800 * 1000
    assert np.array_equal(chk["acc"], slow_acc([bars[c] for c in "ohlcv"], chk["scales"]))
    c = SC.build_probe("probe_mini", bars, "PEPPERSTONE:EURUSD", "1D")
    assert c["blk"]["K"] == 9 and c["blk"]["B"] == 27


# ---------------------------------------------------------------------------------------------------------------------------------------------------- F: local names
ASSIGN_RE = re.compile(r"^\s*(?:(?:var|varip)\s+)?(?:(?:int|float|bool|string|table|color)(?:\[\])?\s+)?([A-Za-z_]\w*)\s*(?::=|=)(?!=)")
FOR_RE = re.compile(r"^\s*for\s+(\w+)\s*=")
FUNC_RE = re.compile(r"^(\w+)\(([^)]*)\)\s*=>")


def declared_names(lines):
    out = []
    for ln in lines:
        m = ASSIGN_RE.match(ln)
        if m:
            out.append(m.group(1))
        m = FOR_RE.match(ln)
        if m:
            out.append(m.group(1))
        m = FUNC_RE.match(ln)
        if m:
            out.append(m.group(1))
            out += [a.strip().split()[-1] for a in m.group(2).split(",") if a.strip()]
    return out


def test_every_name_in_the_added_lines_has_the_prefix():
    blocks = [make(v)[2]["lines"] for v in (4, 5, 6)]
    blocks.append(SC.build_probe("probe_mini", fake_bars(), "PEPPERSTONE:EURUSD", "1D")["blk"]["lines"])
    for lines in blocks:
        names = declared_names(lines)
        assert len(names) > 30
        assert [n for n in names if not n.startswith("zzsc_")] == []
        for must in ("zzsc_pk", "zzsc_pv", "zzsc_pu", "zzsc_h", "zzsc_w", "zzsc_i", "zzsc_blk", "zzsc_kk", "zzsc_bb", "zzsc_dd", "zzsc_bt", "zzsc_bl", "zzsc_fb1", "zzsc_lb1", "zzsc_nb1", "zzsc_fd1"):
            assert must in names
    probe = blocks[-1]
    assert "zzsc_fb" in declared_names(probe) and "zzsc_fb1" in declared_names(probe)
    # the old bare names never appear as a word in a generated line
    for lines in blocks:
        for ln in lines:
            code = re.sub(r'"[^"]*"', '""', ln)
            for bare in ("h", "w", "i", "b", "k", "v", "fb", "lb", "nb", "fd", "dd", "bt", "bl", "use"):
                assert not re.search(r"(?<![\w.])%s(?![\w(])\s*(:=|=(?!=)| [-+*<>])" % bare, code) or ln.lstrip().startswith("//")


def test_compact_script_names_have_the_prefix():
    c = SC.build_compact_scripts(fake_bars(700), "PEPPERSTONE:EURUSD", "1D")[0]
    ls = c["text"].split("\n")
    names = declared_names(ls[ls.index("var int zzsc_K = %d" % c["K"]):])                  # the probe's own preamble lines above are not added lines
    assert [n for n in names if not n.startswith("zzsc_")] == [] and len(names) > 20


# ---------------------------------------------------------------------------------------------------------------------------------------------------- G: compact scripts
def test_compact_sums_equal_block_sums():
    bars = fake_bars(900)
    ks = keys_of(900)
    series = [bars[c] for c in "ohlcv"] + [k["series"] for k in ks]
    scales = [SC.choose_scale(x) for x in series]
    acc = SC.check_sums(series, scales)
    for k, x in enumerate(series):
        ea, er = SC.compact_sums(x, scales[k])
        assert ea == float(sum(int(v) for v in acc[k])) and er == float(sum(int(v) for v in acc[k, 1:]))
        assert ea == math.fsum(acc[k]) and er == math.fsum(acc[k, 1:])
        assert float(ea).is_integer() and ea < 2.0 ** 53


def test_compact_sum_refused_when_not_exact():
    with pytest.raises(ValueError):
        SC.compact_sums(np.full(5000, 1e11), 1.0)


def test_pack_unpack_round_trip():
    rng = np.random.default_rng(3)
    for K in (1, 5, 25, 26, 50, 124, 125):
        codes = [int(x) for x in rng.integers(0, 3, K)]
        packs = SC.pack_codes(codes)
        assert len(packs) == -(-K // 25) and all(float(p).is_integer() and p < 3.0 ** 25 for p in packs)
        assert SC.unpack_codes(packs, K) == codes
    assert SC.pack_codes([2] * 25)[0] == float(3 ** 25 - 1)
    assert SC.pack_codes([1, 2, 0, 1]) == [float(1 + 2 * 3 + 0 + 1 * 27)]


def test_code_rule_matches_two_sums():
    ea = [10.0, 10.0, 10.0, 10.0]
    er = [4.0, 4.0, 4.0, 4.0]
    a = [10.0, 11.0, 10.0, 11.0]
    r = [4.0, 4.0, 5.0, 5.0]
    assert SC.compact_codes_expected(a, r, ea, er) == [0, 1, 2, 2]


def test_compact_table_drops_duplicate_variants_and_infinite_keys():
    bars = fake_bars(400)
    base = bars["c"].copy()
    keys = [{"name": "a", "kind": "float", "expr": "e", "series": base, "base": None},
            {"name": "a~same", "kind": "reading", "expr": "e", "series": base.copy(), "base": "a"},
            {"name": "a~other", "kind": "reading", "expr": "e", "series": base + 1e-3, "base": "a"},
            {"name": "b", "kind": "float", "expr": "e", "series": np.where(np.arange(400) == 3, -np.inf, 1.0), "base": None},
            {"name": "b~ok", "kind": "reading", "expr": "e", "series": np.full(400, 1.5), "base": "b"}]
    t = SC.compact_table(bars, keys)
    assert [r["name"] for r in t["rows"]] == SC.CANDLE_NAMES + ["a", "a~other", "b~ok"]
    assert t["same_as"] == {"a~same": "a"} and [d["name"] for d in t["dropped"]] == ["b"]


def test_compact_script_text_structure():
    bars = fake_bars(700)
    t = SC.compact_table(bars, [{"name": "x", "kind": "float", "expr": "ta.sma(close, 3)", "series": bars["c"] * 2, "base": None}])
    c = SC.render_compact("7", [], t["rows"], t["n"], t["t0_ms"])
    lines = c["text"].split("\n")
    assert lines[0] == "//@version=6" and lines[1] == 'indicator("self-check probe compact 7", overlay = true)' and sum(l.startswith("//") for l in lines) == 2
    assert "table" not in c["text"] and "zzsc_name" not in c["text"] and "zzsc_blk_t" not in c["text"] and "zzsc_exp" not in c["text"]
    assert "float zzsc_v5 = ta.sma(close, 3)" in lines and "zzsc_add(5, zzsc_v5, zzsc_in)" in lines
    assert "if barstate.islast or barstate.islastconfirmedhistory" in lines
    assert 'plot(zzsc_done ? zzsc_checked : na, title = "zzsc__checked", display = display.data_window)' in lines
    assert 'plot(zzsc_done ? array.get(zzsc_pack, 0) : na, title = "zzsc__pack0", display = display.data_window)' in lines and c["J"] == 1
    for arr, key in (("zzsc_ea", "e_all"), ("zzsc_er", "e_rest"), ("zzsc_sc", "scale")):
        got = []
        for l in lines:
            m = re.match(r"    array\.concat\(%s, array\.from\((.*)\)\)$" % arr, l)
            if m:
                assert len(m.group(1).split(", ")) <= 12
                got += [float(x) for x in m.group(1).split(", ")]
        assert got == [r[key] for r in t["rows"]]
    assert max(len(l) for l in lines) <= SC.MAX_LINE and c["bytes"] == len(c["text"].encode())


def test_compact_script_limits():
    bars = fake_bars(300)
    rows = SC.compact_table(bars, [])["rows"]
    many = [dict(rows[0], name="k%d" % i) for i in range(41)]
    with pytest.raises(ValueError):
        SC.render_compact("1", [], rows + many, 300, 0)


def test_compact_scripts_on_fake_bars_and_expect_json():
    bars = fake_bars(700)
    cs = SC.build_compact_scripts(bars, "PEPPERSTONE:EURUSD", "1D")
    assert [c["name"] for c in cs][-1] == "probe_cha" and cs[0]["name"] == "probe_c1"
    for c in cs:
        assert c["K"] - 5 <= 40 and c["J"] == -(-c["K"] // 25)
        j = SC.expect_json_compact(c, "PEPPERSTONE:EURUSD", "1D")
        assert j["compact"] and len(j["names"]) == len(j["e_all"]) == len(j["e_rest"]) == len(j["scales"]) == j["K"]
    allsame = {}
    for c in cs:
        allsame.update(c["same_as"])
    assert allsame and all("~" in k for k in allsame)
    ha = cs[-1]
    assert "request.security(ticker.heikinashi(syminfo.tickerid), timeframe.period, open)" in ha["text"] and "ta.ema" not in ha["text"]


def test_read_compact_decodes_groups_and_follows():
    j = {"compact": True, "label": "x", "build_id": "abcd1234", "N": 600, "K": 9, "J": 1, "pack": 25, "first_rest_bar": 256, "vsep": "~",
         "names": ["__o", "__h", "__l", "__c", "__v", "hma", "hma~half=round", "rsi", "stuff"], "bases": [None] * 5 + [None, "hma", None, None],
         "same_as": {"hma~half=floor": "hma"}, "dropped": [{"name": "m_log0~-inf", "reason": "x"}]}
    codes = [0, 0, 0, 0, 0, 2, 0, 1, 2]
    vals = {"zzsc__checked": 600, "zzsc__pack0": SC.pack_codes(codes)[0]}
    out = SC.format_read(j, vals)
    assert "rsi" in out and "differs only in the first 256 bars" in out and "differs later too" in out
    assert "platform follows: half=round" in out and "same values as the primary" in out and "m_log0~-inf" in out
    codes[5] = 0
    out = SC.format_read(j, dict(vals, zzsc__pack0=SC.pack_codes(codes)[0]))
    assert "identical for: primary, half=round, half=floor" in out
    assert "no value returned" in SC.format_read(j, {"zzsc__checked": 600})


def test_compact_smoke_on_held_candles_if_present():
    if ("PEPPERSTONE:EURUSD", "1D") not in tv_candles.available():
        pytest.skip("candle file absent")
    bars = tv_candles.load("PEPPERSTONE:EURUSD", "1D")
    cs = SC.build_compact_scripts(bars, "PEPPERSTONE:EURUSD", "1D")
    assert len(cs) >= 2 and all(c["n"] == 6715 for c in cs)
    full = SC.build_probe("probe_mini", bars, "PEPPERSTONE:EURUSD", "1D")
    k = 0
    # the candle rows of a compact script equal the block sums of the candle keys
    ck = SC.compact_table(bars, [])["rows"]
    for i in range(5):
        assert ck[i]["e_all"] == float(sum(int(v) for v in full["chk"]["acc"][i])) and ck[i]["e_rest"] == float(sum(int(v) for v in full["chk"]["acc"][i, 1:]))


# ---------------------------------------------------------------------------------------------------------------------------------------------------- round four: H I J K
TUPLE_RE = re.compile(r"^\[([^\]]+)\]\s*=")


def tuple_idents():
    out = set()
    for txt in SC.PS.PINE_EXTRA.values():
        for l in txt.split("\n"):
            m = TUPLE_RE.match(l)
            if m:
                out |= {x.strip() for x in m.group(1).split(",")}
    return out


def test_helper_lines_follow_the_expressions():
    assert SC.helper_lines(["ta.sma(close, 3)"]) == []
    sup = SC.helper_lines(["supt31_d"])
    assert len(sup) == 2 and all("ta.supertrend" in l for l in sup)
    assert SC.helper_lines(["macd_hist"]) == SC.PS.PINE_EXTRA["macd"].split("\n")
    assert len(SC.helper_lines(["supt21_v", "macd_sig"])) == 3


def test_every_helper_identifier_used_is_declared_in_every_compact_part_and_probe():
    bars = fake_bars(400)
    idents = tuple_idents()
    assert {"supt31_d", "macd_line"} <= idents
    texts = [c["text"] for c in SC.build_compact_scripts(bars, "PEPPERSTONE:EURUSD", "1D")]
    texts += [SC.build_probe(n, bars, "PEPPERSTONE:EURUSD", "1D")["text"] for n in SC.probe_set_names()]
    for t in texts:
        lines = t.split("\n")
        head = [l for l in lines[:lines.index("var int zzsc_K = %s" % re.search(r"var int zzsc_K = (\d+)", t).group(1))]] if "var int zzsc_K" in t else lines[:lines.index("// ===== self-check, added lines (everything above is unchanged) =====")]
        declared = set()
        for l in head:
            m = TUPLE_RE.match(l)
            if m:
                declared |= {x.strip() for x in m.group(1).split(",")}
        body = [l for l in lines[len(head):] if l.startswith("float zzsc_v")]
        for l in body:
            for idn in idents:
                if re.search(r"(?<![\w])%s(?![\w])" % re.escape(idn), l.split("=", 1)[1]):
                    assert idn in declared, (idn, l)


def test_compact_parts_have_at_most_40_keys_and_stay_in_order():
    bars = fake_bars(400)
    cs = SC.build_compact_scripts(bars, "PEPPERSTONE:EURUSD", "1D")
    names = [c["name"] for c in cs]
    assert names == ["probe_c%d" % i for i in range(1, len(names))] + ["probe_cha"] and len(names) >= 4
    assert all(c["K"] - 5 <= 40 for c in cs) and SC.COMPACT_MAX_KEYS == 40
    seq = [r["name"] for c in cs[:-1] for r in c["rows"][5:]]
    spec = [k for no in (1, 2, 3) for _, ks in SC.probe_groups(no) for k, _ in ks if k in seq]
    assert seq == spec
    for c in cs[:-1]:                                                  # a key stays with its sent readings
        for r in c["rows"][5:]:
            if r["base"]:
                assert r["base"] in [x["name"] for x in c["rows"]] or r["base"] in [d["name"] for d in c["dropped"]]


def test_compact_void_run_plots_and_t0_line():
    bars = fake_bars(700)
    t = SC.compact_table(bars, [])
    c = SC.render_compact("1", [], t["rows"], t["n"], t["t0_ms"])
    lines = c["text"].split("\n")
    assert "var int zzsc_t0 = 0" in lines
    i = lines.index("if barstate.isfirst")
    assert lines[i + 1] == "    zzsc_t0 := time"
    k = lines.index('plot(zzsc_done ? zzsc_checked : na, title = "zzsc__checked", display = display.data_window)')
    assert lines[k + 1] == 'plot(zzsc_done ? zzsc_t0 / 1000 : na, title = "zzsc__t0", display = display.data_window)'
    assert lines[k + 2] == 'plot(zzsc_done ? bar_index + 1 : na, title = "zzsc__bars", display = display.data_window)'
    assert lines[k + 3].startswith('plot(zzsc_done ? array.get(zzsc_pack, 0)')


COMPACT_J = {"compact": True, "label": "x", "build_id": "abcd1234", "N": 600, "T0_ms": 1_000_000_000_000, "K": 8, "J": 1, "pack": 25, "first_rest_bar": 256, "vsep": "~",
             "names": ["__o", "__h", "__l", "__c", "__v", "hma", "hma~half=round", "rsi"], "bases": [None] * 5 + [None, "hma", None], "same_as": {}, "dropped": []}


def test_read_void_run():
    pk = SC.pack_codes([2] * 8)[0]
    out = SC.format_read(COMPACT_J, {"zzsc__checked": 300, "zzsc__t0": 1_100_000_000, "zzsc__pack0": pk})
    assert out.split("\n")[-1] == "VOID RUN: the platform calculated on another history (checked 300 of 600 bars, first bar %s)" % SC._utc_day(1_100_000_000_000)
    assert "differs" not in out
    out2 = SC.format_read(COMPACT_J, {"zzsc__checked": 600, "zzsc__t0": 1_100_000_000, "zzsc__pack0": pk})
    assert "VOID RUN" in out2 and "checked 600 of 600" in out2
    out3 = SC.format_read(COMPACT_J, {"zzsc__checked": 300, "zzsc__pack0": pk})
    assert "VOID RUN" in out3 and "first bar unknown" in out3
    ok = SC.format_read(COMPACT_J, {"zzsc__checked": 600, "zzsc__t0": 1_000_000_000, "zzsc__pack0": pk})
    assert "VOID" not in ok and "differs later too" in ok
    assert "NO RESULT" in SC.format_read(COMPACT_J, {"zzsc__pack0": pk})


def test_read_follows_phrase_only_when_base_differs():
    # base differs, exactly one other reading identical
    out = SC.format_read(COMPACT_J, {"zzsc__checked": 600, "zzsc__t0": 1_000_000_000, "zzsc__pack0": SC.pack_codes([0, 0, 0, 0, 0, 2, 0, 0])[0]})
    assert "-> platform follows: half=round (the base's present reading is NOT the platform's)" in out
    # base identical, the other differs: plain
    out = SC.format_read(COMPACT_J, {"zzsc__checked": 600, "zzsc__t0": 1_000_000_000, "zzsc__pack0": SC.pack_codes([0, 0, 0, 0, 0, 0, 2, 0])[0]})
    assert "-> platform follows: primary" in out and "NOT the platform" not in out
    # block-script reader
    j = {"label": "x", "build_id": "abcd1234", "N": 600, "B": 3, "K": 8, "block_t_ms": [0, 86400000, 172800000], "names": ["__o", "__h", "__l", "__c", "__v", "hma", "hma~half=floor", "hma~half=round"],
         "dropped": [], "vsep": "~"}
    vals = {"zzsc__different": 1, "zzsc__checked": 600, **{"zzsc__fb__" + n: -1 for n in j["names"]}}
    vals["zzsc__fb__hma"] = 101
    vals["zzsc__fb__hma~half=floor"] = 101
    assert "(the base's present reading is NOT the platform's)" in SC.format_read(j, vals)


def test_custom_compact_script_from_chosen_keys(tmp_path):
    import json
    bars = fake_bars()
    c = SC.write_compact_custom("probe_xt", ["hma_c14", "rma_c20", "macd_l"], out_dir=tmp_path, _allow_any_dir=True, bars=bars)
    names = [r["name"] for r in c["rows"]]
    assert names[:5] == SC.CANDLE_NAMES and names[5] == "hma_c14" and "rma_c20" in names and "macd_l" in names
    assert "hma_c14" + SC.VSEP + "sqrt=floor" in names and ("hma_c14" + SC.VSEP + "sqrt=round") in c["same_as"]          # the reading equal to the primary is not sent twice
    assert "ta.macd(close, 12, 26, 9)" in c["text"] and "supt" not in c["text"]                                           # helper line only where a key needs it
    j = json.loads((tmp_path / "probe_xt__EURUSD_1D.expect.json").read_text())
    assert j["compact"] and j["names"] == names and j["build_id"] == c["build_id"]
    with pytest.raises(ValueError):
        SC.build_compact_custom("probe_xt", ["no_such_key"], bars, "PEPPERSTONE:EURUSD", "1D")
    with pytest.raises(ValueError):
        SC.build_compact_custom("mine", ["hma_c14"], bars, "PEPPERSTONE:EURUSD", "1D")
    text = SC.explain("probe_xt", out_dir=tmp_path)                       # the explain command reads a compact expectation file as well
    assert "compact form" in text and "hma_c14" in text
