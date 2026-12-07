# -*- coding: utf-8 -*-
"""Tests of the manual route: export loader, export comparison, paste-ready copies. Engineering only: real bars are used as input arrays for equality checks, nothing is simulated or scored.
Market data is read only through harness.real_bars and written only into pytest's temporary folder. Test (e) reads the private folder and is skipped if it is missing."""
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_videoset_d import compare_export as CE  # noqa: E402
from research.p3_videoset_d import export_csv as X  # noqa: E402
from research.p3_videoset_d import harness as H  # noqa: E402
from research.p3_videoset_d import ind_chandelier, ind_supertrend, ind_ut_bot  # noqa: E402
from research.p3_videoset_d import manual_copy as MC  # noqa: E402
from research.p3_videoset_d import probe_spec as PS  # noqa: E402

PORTS = {"supertrend": ind_supertrend, "ut_bot": ind_ut_bot, "chandelier": ind_chandelier}
N = 1200


@pytest.fixture(scope="module")
def bars():
    return H.real_bars("EURUSD", "D1", N)


def _cell(x, exact=False):
    if x != x:
        return ""
    if exact:
        return str(int(round(x)))
    return repr(float(x))


def make_csv(bars, shorts, time_fmt="unix", decimals=None, bi_offset=0, cut=0, nan_word=False, long_n=None, extra=None):
    """Export-shaped text. The ports run on `bars` (or on `long_n` bars if given and the file is cut to the last rows: `cut` rows removed from the front)."""
    t = bars["t"]
    cols, heads = [], []
    for s in shorts:
        mod = PORTS[s]
        out = mod.compute(bars, **mod.META["defaults"])
        heads.append(s + "__v")
        cols.append(bars["v"])
        heads.append(s + "__bar_index")
        cols.append(np.arange(len(t), dtype=float) + bi_offset)
        for k, spec in mod.META["outputs"].items():
            a = np.asarray(out[k], dtype=float)
            if decimals is not None and spec["kind"] not in ("event", "side"):
                a = np.round(a, decimals)
            heads.append("%s__%s" % (s, k))
            cols.append(a)
    for h, a in (extra or {}).items():
        heads.append(h)
        cols.append(a)
    kinds = {}
    for s in shorts:
        for k, spec in PORTS[s].META["outputs"].items():
            kinds["%s__%s" % (s, k)] = spec["kind"]
    lines = ["time,open,high,low,close,Volume," + ",".join(heads)]
    for i in range(cut, len(t)):
        if time_fmt == "unix":
            ts = str(int(t[i]))
        elif time_fmt == "ms":
            ts = str(int(t[i]) * 1000)
        else:
            ts = datetime.fromtimestamp(int(t[i]), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        cells = [ts, repr(float(bars["o"][i])), repr(float(bars["h"][i])), repr(float(bars["l"][i])), repr(float(bars["c"][i])), repr(float(bars["v"][i]))]
        for h, a in zip(heads, cols):
            x = a[i]
            if x != x:
                cells.append("NaN" if (nan_word and i % 2) else "")
            else:
                cells.append(_cell(x, kinds.get(h) in ("event", "side")) if h in kinds else repr(float(x)))
        lines.append(",".join(cells))
    return "\n".join(lines) + "\n"


def _run(text, tmp_path, **kw):
    p = tmp_path / "chart.csv"
    p.write_text(text, encoding="utf-8")
    return CE.run(str(p), **kw), p


# ---------------------------------------------------------------------------------------------------------------------------------------------- (a) round trip
@pytest.mark.parametrize("time_fmt,decimals", [("unix", None), ("iso", None), ("unix", 6), ("ms", 6)])
def test_round_trip_equal(bars, tmp_path, time_fmt, decimals):
    text = make_csv(bars, list(PORTS), time_fmt=time_fmt, decimals=decimals, nan_word=True)
    res, p = _run(text, tmp_path)
    assert res["exit_code"] == 0, CE.format_text(res)
    assert [r["verdict"] for r in res["indicators"]] == ["EQUAL"] * 3
    for r in res["indicators"]:
        assert all(k["status"] == "ok" for k in r["rows"])
        assert not r["startup_notice"] and r["bar_index_first"] == 0
    if decimals:
        # the file carries at most 6 decimals: the tolerance of a rounded line column is half a unit of the 6th decimal
        row = next(k for k in res["indicators"][0]["rows"] if k["kind"] == "line")
        assert row["decimals"] <= 6 and row["tol"] == pytest.approx(0.5e-6, rel=1e-6)
    rep = tmp_path / "r.md"
    assert CE.main([str(p), "--report", str(rep)]) == 0
    assert "EQUAL" in rep.read_text()
    vol = [v for v in res["volumes"] if v["name"].startswith("Volume")][0]
    assert vol["sum"] == pytest.approx(float(bars["v"].sum())) and vol["first"] == bars["v"][0] and vol["last"] == bars["v"][-1]


def test_only_and_skip(bars, tmp_path):
    res, _ = _run(make_csv(bars, list(PORTS)), tmp_path, only=["ut_bot"], skip_first=10)
    assert [r["short"] for r in res["indicators"]] == ["ut_bot"] and res["indicators"][0]["rows"][0]["bars"] == N - 10


# ---------------------------------------------------------------------------------------------------------------------------------------------- (b) planted errors
def test_planted_value_and_flipped_event(bars, tmp_path, capsys):
    text = make_csv(bars, ["supertrend"])
    lines = text.splitlines()
    head = lines[0].split(",")
    ci_val, ci_ev = head.index("supertrend__up_band"), head.index("supertrend__buy")
    row_val, row_ev = 400, 700
    for row, ci, f in ((row_val, ci_val, lambda s: repr(float(s) + 0.01)), (row_ev, ci_ev, lambda s: "1" if s in ("0", "") else "0")):
        cells = lines[row + 1].split(",")
        assert cells[ci] != ""
        cells[ci] = f(cells[ci])
        lines[row + 1] = ",".join(cells)
    p = tmp_path / "bad.csv"
    p.write_text("\n".join(lines) + "\n")
    res = CE.run(str(p))
    r = res["indicators"][0]
    assert r["verdict"] == "DIFFERENT" and res["exit_code"] == 1
    rows = {k["key"]: k for k in r["rows"]}
    assert rows["up_band"]["n_diff"] == 1 and rows["up_band"]["first_index"] == row_val
    assert rows["up_band"]["first_time"] == int(bars["t"][row_val]) and rows["up_band"]["max_abs"] == pytest.approx(0.01, rel=1e-3)
    assert rows["buy"]["n_diff"] == 1 and rows["buy"]["first_index"] == row_ev and rows["buy"]["first_time"] == int(bars["t"][row_ev])
    assert sorted(r["diff_keys"]) == ["buy", "up_band"]
    code = CE.main([str(p)])
    out = capsys.readouterr().out
    assert code == 1 and "DIFFERENT" in out and datetime.fromtimestamp(int(bars["t"][row_ev]), tz=timezone.utc).strftime("%Y-%m-%d %H:%M") in out


def test_error_in_early_stretch_is_startup(bars, tmp_path):
    text = make_csv(bars, ["supertrend"])
    lines = text.splitlines()
    ci = lines[0].split(",").index("supertrend__up_band")
    cells = lines[21].split(",")
    cells[ci] = repr(float(cells[ci]) + 1.0)
    lines[21] = ",".join(cells)
    res, _ = _run("\n".join(lines) + "\n", tmp_path)
    r = res["indicators"][0]
    assert r["verdict"] == "EQUAL AFTER START-UP" and r["startup_len"] == 21 and res["exit_code"] == 0


# ---------------------------------------------------------------------------------------------------------------------------------------------- (c) file starts after the platform's first bar
def test_bar_index_start_notice(bars, tmp_path, capsys):
    cut = 500
    text = make_csv(bars, ["ut_bot", "supertrend"], cut=cut, bi_offset=0)           # ports ran on the longer series, file cut; bar_index continues at 500
    cut_bars = {k: v[cut:] for k, v in bars.items()}
    p = tmp_path / "cut.csv"
    p.write_text(text)
    res = CE.run(str(p))
    for r in res["indicators"]:
        assert r["startup_notice"] and r["bar_index_first"] == cut
        assert r["verdict"] in CE.OK_VERDICTS, CE.format_text(res)
        assert r["half_ok"] is True
    assert len(cut_bars["t"]) == N - cut
    CE.main([str(p)])
    out = capsys.readouterr().out
    assert "NOTICE: bar_index of the first row is 500" in out and "last half of the file only" in out


def test_tf_minutes_derived_for_turtle(bars, tmp_path):
    from research.p3_videoset_d import ind_ict_turtle
    PORTS["ict_turtle"] = ind_ict_turtle
    try:
        b = {k: v[:600] for k, v in bars.items()}
        mod = ind_ict_turtle
        params = dict(mod.META["defaults"], tf_minutes=1440.0, higher_tf_minutes=10080)
        out = mod.compute(b, **params)
        t = b["t"]
        lines = ["time,open,high,low,close,Volume,ict_turtle__v,ict_turtle__bar_index," + ",".join("ict_turtle__" + k for k in ("buy", "sell", "range_high"))]
        for i in range(len(t)):
            rh = out["range_high"][i]
            lines.append(",".join([str(int(t[i]))] + [repr(float(b[k][i])) for k in ("o", "h", "l", "c", "v", "v")] + [str(i), str(int(out["buy"][i])), str(int(out["sell"][i])), "" if rh != rh else repr(float(rh))]))
        res, _ = _run("\n".join(lines) + "\n", tmp_path, overrides={"ict_turtle": {"higher_tf_minutes": 10080}})
        r = res["indicators"][0]
        assert any("tf_minutes not given: derived 1440" in n for n in r["notes"])
        assert r["verdict"] == "EQUAL", CE.format_text(res)
    finally:
        PORTS.pop("ict_turtle", None)


# ---------------------------------------------------------------------------------------------------------------------------------------------- (d) loader
def test_duplicate_headers_and_empty_cells():
    txt = ("Time,Open,High,Low,Close,Volume,a__x,a__x,a__bar_index,b__y,a__x\n"
           "2024-01-01T00:00:00Z,1,2,0.5,1.5,10,1.25,NaN,0,na,7\n"
           "2024-01-01T01:00:00Z,1,2,0.5,1.5,0,,null,1,1e-05,8\n"
           "2024-01-01 03:00:00+01:00,1,2,0.5,1.5,5,NAN,3,2,,9\n")
    d = X.load_export(txt)
    assert d.t.tolist() == [1704067200, 1704070800, 1704074400]
    assert d.t.dtype == np.int64
    assert list(d.columns) == ["a__x", "a__x#2", "a__bar_index", "b__y", "a__x#3"]
    assert np.isnan(d.columns["a__x"][1]) and d.columns["a__x"][0] == 1.25 and np.isnan(d.columns["a__x#2"][0]) and d.columns["a__x#2"][2] == 3.0
    assert d.columns["a__x#3"].tolist() == [7, 8, 9] and np.isnan(d.columns["b__y"][0]) and d.columns["b__y"][1] == 1e-05
    assert d.decimals["a__x"] == 2 and d.decimals["b__y"] == 5 and d.decimals["a__bar_index"] == 0
    g, rest = X.group_columns(d.columns)
    assert set(g) == {"a", "b"} and set(g["a"]) == {"x", "x#2", "bar_index", "x#3"} and rest == {}
    assert X.group_decimals(d)["a"]["x"] == 2
    assert d.volume.tolist() == [10, 0, 5]


def test_time_variants_and_errors():
    base = "time,open,high,low,close\n%s,1,2,0.5,1.5\n"
    assert X.load_export(base % "1704067200").t[0] == 1704067200
    assert X.load_export(base % "1704067200.0").t[0] == 1704067200
    assert X.load_export(base % "1704067200000").t[0] == 1704067200
    assert X.load_export(base % "2024-01-01").t[0] == 1704067200
    assert X.load_export(base % "2024-01-01T01:00:00+01:00").t[0] == 1704067200
    d = X.load_export("TIME;Open;HIGH;Low;CLOSE;x\n2024-01-01T00:00:00;1,5;2;0,5;1;3,25\n")
    assert d.o[0] == 1.5 and d.columns["x"][0] == 3.25 and d.decimals["x"] == 2 and any("UTC" in n for n in d.notes)
    for bad, word in (("time,open,high,low\n1,2,3,4\n", "close"), ("open,high,low,close\n1,2,3,4\n", "time"), ("time,open,high,low,close\n", "no data rows"),
                      ("time,open,high,low,close\nabc,1,2,3,4\n", "neither"), ("time,open,high,low,close\n1,x,2,3,4\n", "non-numeric"), ("time,open,high,low,close\n1,1,2,3,4\n1,1,2,3,4\n", "duplicate times")):
        with pytest.raises(X.ExportFormatError, match=word):
            X.load_export(bad)
    d = X.load_export("time,open,high,low,close\n2,1,1,1,1\n1,1,1,1,1\n")
    assert d.t.tolist() == [1, 2] and any("sorted" in n for n in d.notes)


# ---------------------------------------------------------------------------------------------------------------------------------------------- probes in the comparison
def _probe_text(bars, rounding=None, plant=None):
    b = {k: v for k, v in bars.items()}
    S = {"bi": np.arange(len(b["t"]), dtype=float), "tm": b["t"].astype(float) * 1000, "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"]}
    D = PS.derived(S)
    cols = {k: S[k] for k, _ in PS.BASE}
    for p in PS.PROBES:
        if p["file"] == 1:
            cols[p["key"]] = np.asarray(p["fn"](D), dtype=float)
    if plant:
        a = cols[plant[0]].copy()
        a[plant[1]] += 1.0
        cols[plant[0]] = a
    heads = ["p1__" + k for k in cols]
    L = ["time,open,high,low,close,Volume," + ",".join(heads)]
    for i in range(len(b["t"])):
        row = [str(int(b["t"][i]))] + [repr(float(b[k][i])) for k in ("o", "h", "l", "c", "v")]
        for k, a in cols.items():
            x = a[i]
            row.append("" if x != x else (repr(float(x)) if rounding is None or k in ("bi", "tm", "o", "h", "l", "c", "v") else repr(round(float(x), rounding))))
        L.append(",".join(row))
    return "\n".join(L) + "\n"


def test_probe_table_through_probe_check(bars, tmp_path, capsys):
    b = {k: v[:700] for k, v in bars.items()}
    res, p = _run(_probe_text(b, rounding=7), tmp_path)
    assert res["exit_code"] == 0 and res["probes"][0]["ok"] and res["probes"][0]["rows"]
    assert CE.main([str(p)]) == 0 and "== probe p1: ALL KEYS MATCH" in capsys.readouterr().out
    res, p = _run(_probe_text(b, plant=("atr14", 300)), tmp_path)
    assert res["exit_code"] == 1 and not res["probes"][0]["ok"]
    bad = [r for r in res["probes"][0]["rows"] if not r["key_ok"]]
    assert {r["key"] for r in bad} == {"atr14"}


# ---------------------------------------------------------------------------------------------------------------------------------------------- (e) the manual copies (private folder)
_PRIV = pytest.mark.skipif(not (H.PRIVATE_DIR.exists() and H.INSTRUMENTED_DIR.exists()), reason="private folder %s not available" % H.PRIVATE_DIR)


@_PRIV
@pytest.mark.parametrize("short", MC.SHORTS)
def test_manual_copy(short):
    c = MC.build_copy(short)
    meta = c["meta"]
    raw = Path(meta["source_file"]).read_bytes()
    assert c["text"].encode("utf-8").startswith(raw)
    app = c["text"][len(raw.decode("utf-8")):]
    titles = [ln.split('title="')[1].rsplit('"', 1)[0] for ln in app.splitlines() if ln.startswith("plot(")]
    assert titles and all(t.startswith(short + "__") for t in titles) and len(set(titles)) == len(titles)
    assert short + "__v" in titles
    assert not re.search(r"plot\((time|open|high|low|close)\s*,", app)
    assert c["n_total"] <= 64 and c["n_total"] == c["n_source_plots"] + len(titles)
    exposed = {k for k, *_ in c["exposed"]}
    not_exposed = set(c["not_exposed"])
    assert exposed | not_exposed == set(meta["outputs"]) and not (exposed & not_exposed)
    assert not_exposed == set(MC.DOCUMENTED_NOT_EXPOSED.get(short, []))
    assert titles == ["%s__%s" % (short, k) for k in meta["outputs"] if k in exposed] + [short + "__v"] + ([short + "__bar_index"] if c["version"] >= 2 else [])
    if c["version"] == 1:
        assert short in ("cm_slingshot", "cm_ultima") and "bar_index" not in app and "title = " not in app
    f = MC.MANUAL_DIR / ("%s.txt" % short)
    if f.exists():
        assert f.read_bytes() == c["text"].encode("utf-8")


@_PRIV
def test_manual_counts_and_not_exposed_documented():
    assert MC.DOCUMENTED_NOT_EXPOSED["sr_logreg"].__len__() == 8 and MC.DOCUMENTED_NOT_EXPOSED["ict_unicorn"].__len__() == 2
    assert len(MC.SHORTS) == 21


def test_manual_guard_refuses_repository(tmp_path):
    with pytest.raises(ValueError, match="repository"):
        MC.check_out_dir(MC.REPO_ROOT / "mt5_bot" / "research" / "x")
    with pytest.raises(ValueError, match="goes only"):
        MC.check_out_dir(tmp_path)
    assert MC.check_out_dir(tmp_path, _allow_any_dir=True) == tmp_path


# ---------------------------------------------------------------------------------------------------------------------------------------------- (f) probe copies
@pytest.mark.parametrize("no", [1, 2, 3, 4])
def test_probe_copies_prefixed(no):
    txt = MC.probe_copy(no)
    pre = MC.PROBE_PREFIX[no] + "__"
    plots = [ln for ln in txt.split("\n") if ln.startswith("plot(")]
    assert plots and len(plots) <= 64
    for ln in plots:
        assert re.search(r'title = "%s\w+"\)$' % pre, ln), ln
    from research.p3_videoset_d import gen_probes
    assert len(plots) == gen_probes.render(no).count("\nplot(")
    f = MC.MANUAL_DIR / MC.PROBE_FILE[no]
    if f.exists():
        assert f.read_text(encoding="utf-8") == txt


def test_seal_cut_removes_sealed_rows_and_compare_refuses(tmp_path):
    """Lead 2026-12-07 (I-054): rows from 2025-12-01 are cut before anything reads the file; the comparison refuses an uncut file."""
    import pytest
    from research.p3_videoset_d import seal_cut as S, export_csv as X, compare_export as C
    rows = ["time,open,high,low,close,x__a"]
    t0 = S.SEALED_START - 3 * 86400
    for i in range(6):
        rows.append("%d,1,2,0.5,1.5,%d" % (t0 + i * 86400, i))
    f = tmp_path / "e.csv"
    f.write_text("\n".join(rows) + "\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        S.assert_unsealed(X.load_export(f).t)
    out = S.cut_file(f)
    assert not f.exists() and out.exists()
    d = X.load_export(out)
    assert len(d.t) == 3 and int(d.t.max()) < S.SEALED_START
    S.assert_unsealed(d.t)
    iso = tmp_path / "i.csv"
    iso.write_text("time,open,high,low,close\n2025-11-28T00:00:00Z,1,2,0.5,1.5\n2025-12-01T00:00:00Z,1,2,0.5,1.5\n2026-03-02T00:00:00+00:00,1,2,0.5,1.5\n", encoding="utf-8")
    d2 = X.load_export(S.cut_file(iso))
    assert len(d2.t) == 1
    # corrected 2026-12-07: the platform stamps the trading day of Monday 2025-12-01 with its opening time, Sunday 2025-11-30 22:00 UTC; that bar is sealed too.
    sun = tmp_path / "s.csv"
    sun.write_text("time,open,high,low,close\n2025-11-27T22:00:00Z,1,2,0.5,1.5\n2025-11-30T22:00:00Z,1,2,0.5,1.5\n", encoding="utf-8")
    d3 = X.load_export(S.cut_file(sun))
    assert len(d3.t) == 1
