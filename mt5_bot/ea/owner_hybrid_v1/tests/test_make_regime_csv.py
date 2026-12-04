import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_regime_csv as m  # noqa: E402

D = dt.date


def bdays(start, n):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def fixture():
    days = bdays(D(2015, 1, 1), 1400)
    vix = [(d, 10.0 + i) for i, d in enumerate(days)]
    vix3m = [(d, 20.0) for d in days]
    dfii = [(d, 0.01 * i) for i, d in enumerate(days)]
    cot, rep = [], D(2015, 1, 6)                      # Tuesdays, release the Friday after
    for i in range(260):
        cot.append((rep, rep + dt.timedelta(days=3), float(i)))
        rep += dt.timedelta(days=7)
    return days, vix, vix3m, dfii, cot


def test_monday_after():
    assert m.monday_after(D(2020, 1, 3)) == D(2020, 1, 6)       # Friday -> Monday
    assert m.monday_after(D(2020, 1, 6)) == D(2020, 1, 13)      # Monday release -> the next Monday


def test_no_value_from_the_same_day_or_later():
    days, vix, vix3m, dfii, cot = fixture()
    rows = m.build_rows(vix, vix3m, dfii, cot)
    by = {r[0]: r for r in rows}
    vd = dict(vix)
    idx = {d: i for i, d in enumerate(days)}
    for day in (D(2019, 3, 13), D(2019, 3, 18), D(2019, 3, 16)):     # Wednesday, Monday, Saturday
        r = by[day]
        prev = max(d for d in days if d < day)
        assert abs(r[2] - vd[prev] / 20.0) < 1e-12                   # T-1 close, never the close of D
        j = idx[prev] - 1                                            # T-2
        assert abs(r[3] - (dfii[j][1] - dfii[j - 20][1])) < 1e-12
        assert r[1] == day + dt.timedelta(days=1)


def test_cot_switches_on_monday_and_percentile():
    days, vix, vix3m, dfii, cot = fixture()
    rows = {r[0]: r for r in m.build_rows(vix, vix3m, dfii, cot)}
    # rising series: the newest report is always the largest -> 100; the first row needs 156 reports in use
    first = min(rows)
    assert first == m.monday_after(cot[155][1])
    assert all(abs(r[4] - 100.0) < 1e-9 for r in rows.values())
    cot2 = list(cot)
    cot2[200] = (cot[200][0], cot[200][1], -1.0)                     # one report below all others
    rows2 = {r[0]: r for r in m.build_rows(vix, vix3m, dfii, cot2)}
    mon = m.monday_after(cot[200][1])
    assert abs(rows2[mon][4] - 100.0 / 156) < 1e-9                   # in use from that Monday
    assert abs(rows2[mon - dt.timedelta(days=1)][4] - 100.0) < 1e-9  # not on the Sunday before
    assert abs(rows2[mon + dt.timedelta(days=6)][4] - 100.0 / 156) < 1e-9


def test_unknown_release_is_never_the_newest():
    days, vix, vix3m, dfii, cot = fixture()
    cot2 = list(cot)
    cot2[200] = (cot[200][0], None, -1.0)
    rows2 = {r[0]: r for r in m.build_rows(vix, vix3m, dfii, cot2)}
    assert all(abs(r[4] - 100.0) < 1e-9 for r in rows2.values())


def test_format_and_sealed(tmp_path):
    days, vix, vix3m, dfii, cot = fixture()
    rows = m.build_rows(vix, vix3m, dfii, cot)
    text = m.format_rows(rows)
    lines = text.split("\r\n")
    assert lines[0] == "date_utc,valid_until_utc,vix_ratio,dfii10_chg20d,cot"
    p = lines[1].split(",")
    assert len(p) == 5 and len(p[0]) == 10 and p[0][4] == "." and p[1].endswith(" 01:00")
    assert max(r[0] for r in rows) < m.SEALED
    f = tmp_path / "x.tsv"
    f.write_text("date\tvalue\tavailable_from\n2025-12-01\t1.0\t0\n")
    try:
        m.read_fred(f)
        assert False
    except ValueError:
        pass
