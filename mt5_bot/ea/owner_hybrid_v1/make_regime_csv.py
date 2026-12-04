"""Writes regime_state.csv for the owner's Expert Advisor Robertino_Hybrid_v1.mq5 (his code, not kept in this repository).

The file format is the one his code reads: date_utc,valid_until_utc,vix_ratio,dfii10_chg20d,cot
One row per calendar day D: valid from D 00:00 until D+1 01:00 (the pattern of the example in his code).

Column meanings are the comments of his code:
  vix_ratio      "VIX / VIX3M (T-1 close)"
  dfii10_chg20d  "20-day change in 10Y Real Yield (T-2 lagged)"
  cot            "156-week COT Managed Money percentile (Monday 01:00 UTC lagged)"

READINGS THAT ARE THE LEAD'S, NOT THE OWNER'S, until he confirms them (run_log I-033):
  R1  T-1 = the latest day before D on which both VIX and VIX3M have a close.
  R2  T-2 = the second-latest DFII10 observation day before D; "20-day" = 20 observations earlier than that one;
      the change is in percentage points (DFII10 is quoted in percent).
  R3  COT = gold COMEX (code 088691), disaggregated report, futures only, managed money NET (long - short);
      percentile = share of the latest 156 reports (the newest included) that are <= the newest, times 100.
  R4  a COT report is used from the first Monday after its release day; reports whose release day is not established
      are never the newest report (they enter the 156-report window once a later report is in use).
  R5  no row is written before all three values exist; nothing dated 2025-12-01 or later is read or written.

Nothing is downloaded here and no market data is created: the values are FRED / CFTC figures from the cache built by
`python3 -m extdata.fetch`, divided, subtracted and ranked as stated above.
"""
import argparse
import bisect
import datetime as dt
import hashlib
from pathlib import Path

SEALED = dt.date(2025, 12, 1)
HEADER = "date_utc,valid_until_utc,vix_ratio,dfii10_chg20d,cot"
COT_WINDOW = 156
CHG_OBS = 20


def read_fred(path):
    """[(date, value)] sorted, missing values dropped."""
    out = []
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    head = lines[0].split("\t")
    i_d, i_v = head.index("date"), head.index("value")
    for ln in lines[1:]:
        if not ln:
            continue
        p = ln.split("\t")
        if p[i_v] == "":
            continue
        d = dt.date.fromisoformat(p[i_d])
        if d >= SEALED:
            raise ValueError("%s holds a row dated %s at or after the sealed cut" % (path, d))
        out.append((d, float(p[i_v])))
    out.sort()
    return out


def read_cot(path):
    """[(report_date, release_date or None, mm_long - mm_short)] sorted by report date."""
    out = []
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    head = lines[0].split("\t")
    i_d, i_r = head.index("date"), head.index("release_date")
    i_l, i_s = head.index("mm_long"), head.index("mm_short")
    for ln in lines[1:]:
        if not ln:
            continue
        p = ln.split("\t")
        d = dt.date.fromisoformat(p[i_d])
        if d >= SEALED:
            raise ValueError("%s holds a row dated %s at or after the sealed cut" % (path, d))
        try:
            rel = dt.date.fromisoformat(p[i_r])
        except ValueError:
            rel = None
        if p[i_l] == "" or p[i_s] == "":
            continue
        out.append((d, rel, float(p[i_l]) - float(p[i_s])))
    out.sort(key=lambda r: r[0])
    return out


def monday_after(day):
    """First Monday strictly after `day`."""
    return day + dt.timedelta(days=(7 - day.weekday()) % 7 or 7)


def build_rows(vix, vix3m, dfii, cot, first=None, last=None):
    """Rows (date, valid_until, vix_ratio, chg20d, cot_pct) for every calendar day on which all three exist."""
    v3 = dict(vix3m)
    both = [(d, v / v3[d]) for d, v in vix if d in v3 and v3[d] > 0]
    both_dates = [d for d, _ in both]
    df_dates = [d for d, _ in dfii]
    net = [n for _, _, n in cot]
    usable = []                                   # (usable_from_monday, index in cot), known releases only
    for i, (rep, rel, _) in enumerate(cot):
        if rel is not None:
            usable.append((monday_after(rel), i))
    usable.sort()
    best, run = [], -1                            # newest report index usable at each usable-from date
    for _, i in usable:
        run = max(run, i)
        best.append(run)
    usable_days = [u for u, _ in usable]
    lo = min(both_dates[0], df_dates[0]) if both and dfii else None
    if lo is None:
        return []
    first = first or lo
    last = min(last or (SEALED - dt.timedelta(days=1)), SEALED - dt.timedelta(days=1))
    rows = []
    day = first
    while day <= last:
        i = bisect.bisect_left(both_dates, day) - 1            # R1: latest close before D
        j = bisect.bisect_left(df_dates, day) - 2              # R2: second-latest observation before D
        k = bisect.bisect_right(usable_days, day) - 1          # R4: newest report in use on D
        if i >= 0 and j - CHG_OBS >= 0 and k >= 0 and best[k] + 1 >= COT_WINDOW:
            c = best[k]
            window = net[c + 1 - COT_WINDOW:c + 1]
            pct = 100.0 * sum(1 for x in window if x <= net[c]) / COT_WINDOW      # R3
            chg = dfii[j][1] - dfii[j - CHG_OBS][1]
            rows.append((day, day + dt.timedelta(days=1), both[i][1], chg, pct))
        day += dt.timedelta(days=1)
    return rows


def format_rows(rows):
    out = [HEADER]
    for d, v, ratio, chg, pct in rows:
        out.append("%s,%s 01:00,%.4f,%.2f,%.1f" % (d.strftime("%Y.%m.%d"), v.strftime("%Y.%m.%d"), ratio, chg, pct))
    return "\r\n".join(out) + "\r\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", default="/home/user/ext_cache")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    c = Path(a.cache)
    rows = build_rows(read_fred(c / "fred" / "VIXCLS.tsv"), read_fred(c / "fred" / "VXVCLS.tsv"),
                      read_fred(c / "fred" / "DFII10.tsv"), read_cot(c / "cftc" / "disagg_088691.tsv"))
    text = format_rows(rows)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(text.encode("ascii"))
    print("rows %d  first %s  last %s  sha256 %s" % (len(rows), rows[0][0], rows[-1][0],
                                                      hashlib.sha256(text.encode("ascii")).hexdigest()))


if __name__ == "__main__":
    main()
