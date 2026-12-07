# -*- coding: utf-8 -*-
"""Clock of the cocoa settlement spike on the 1-minute discovery bars. Structure only: bar times and tick
volumes, no prices, no returns. Not counted toward N (description).

Question (before addendum 20 is frozen): P3-0175 found the busiest minute at 18:48 / 18:49 server time in most
sessions and one hour later in a few weeks. Is the spike at a fixed LONDON minute all year when the server clock
is read as New York time plus 7 hours, and does the session's last bar move with it in those weeks?

Per session with at least 300 bars: the minute (server clock) of the bar with the highest tick volume among the
bars that open from 18:30 to 20:10 server time; the same bar's minute on the London clock under the rule
'server = New York + 7 hours' (tz database for New York and London); the session's first and last bar minute."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.common import m1loader, runlog  # noqa: E402

SYMBOL = "Cocoa"
OUT = Path(__file__).resolve().parent / "tables"
SERVER_MINUS_NEW_YORK_H = 7
MIN_BARS = 300


def london_minute(t_server: np.ndarray) -> np.ndarray:
    """Minute of the day on the London clock of bars stamped on the server clock (epoch seconds of the server's
    wall time), under the rule server = New York + 7 hours."""
    ny = pd.to_datetime(np.asarray(t_server, np.int64) - SERVER_MINUS_NEW_YORK_H * 3600, unit="s")
    ldn = pd.DatetimeIndex(ny).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("Europe/London")
    return (ldn.hour * 60 + ldn.minute).to_numpy().astype(np.int64)


def hm(m) -> str:
    return "%02d:%02d" % (int(m) // 60, int(m) % 60)


def main():
    dh = m1loader.m1_data_hash()
    run = runlog.new_run("P3", script="research/p1_m1/settle_clock.py", data_hash=dh, export_name="mt5bot_export_m1")
    rid = run.run_id
    df = m1loader.load_m1_bars(SYMBOL, period="discovery")
    t = df["time"].to_numpy().astype(np.int64)
    v = df["tick_volume"].to_numpy().astype(np.float64)
    sid, first, last = m1loader.sessions(t)
    mod = (t % 86400) // 60
    lmod = london_minute(t)
    rows = []
    for k in range(len(first)):
        a, b = int(first[k]), int(last[k])
        if b - a + 1 < MIN_BARS:
            continue
        ix = np.arange(a, b + 1)
        w = ix[(mod[ix] >= 18 * 60 + 30) & (mod[ix] <= 20 * 60 + 10)]
        if len(w) == 0:
            rows.append({"date": str(pd.to_datetime(t[a], unit="s").date()), "first_bar": hm(mod[a]), "last_bar": hm(mod[b]), "busiest_server": "", "busiest_london": ""})
            continue
        i = int(w[np.argmax(v[w])])
        rows.append({"date": str(pd.to_datetime(t[a], unit="s").date()), "month": int(pd.to_datetime(t[a], unit="s").month), "first_bar": hm(mod[a]), "last_bar": hm(mod[b]),
                     "busiest_server": hm(mod[i]), "busiest_london": hm(lmod[i]), "minutes_before_last_bar": int((t[b] - t[i]) // 60)})
    d = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True)
    f1 = OUT / ("settle_clock_%s_sessions.csv" % rid)
    d.to_csv(f1, index=False)

    def bucket_server(x):
        return {"18:48": "18:48-18:49", "18:49": "18:48-18:49", "19:48": "19:48-19:49", "19:49": "19:48-19:49"}.get(x, "other")

    def bucket_london(x):
        return "16:48-16:49" if x in ("16:48", "16:49") else "other"

    d["server_bucket"] = d["busiest_server"].map(bucket_server)
    d["london_bucket"] = d["busiest_london"].map(bucket_london)
    n = len(d)
    lines = ["run %s | data %s | %s discovery 1-minute bars, %s .. %s | structure only (times and tick volumes) | sessions with at least %d bars: %d"
             % (rid, dh[:16], SYMBOL, d["date"].min(), d["date"].max(), MIN_BARS, n), ""]
    lines.append("busiest bar of 18:30-20:10 server time, by server minute:")
    for kx, c in d["server_bucket"].value_counts().items():
        lines.append("  %-12s %5d  %.1f%%" % (kx, c, 100.0 * c / n))
    lines.append("the same bar on the London clock (rule: server = New York + 7 h):")
    for kx, c in d["london_bucket"].value_counts().items():
        lines.append("  %-12s %5d  %.1f%%" % (kx, c, 100.0 * c / n))
    lines.append("")
    lines.append("server bucket x London bucket:")
    lines.append(pd.crosstab(d["server_bucket"], d["london_bucket"]).to_string())
    lines.append("")
    lines.append("server bucket x last bar of the session (last-bar minutes with at least 5 sessions):")
    ct = pd.crosstab(d["last_bar"], d["server_bucket"])
    lines.append(ct[ct.sum(axis=1) >= 5].to_string())
    lines.append("")
    lines.append("minutes from the busiest bar to the session's last bar, by server bucket (most frequent values):")
    for kx, sub in d.groupby("server_bucket"):
        vc = sub["minutes_before_last_bar"].value_counts().head(4)
        lines.append("  %-12s %s" % (kx, "; ".join("%d min: %d" % (int(a_), int(b_)) for a_, b_ in vc.items())))
    lines.append("")
    lines.append("sessions with the busiest bar at 19:48-19:49 server time, by month: " + "; ".join("%d: %d" % (int(m_), int(c_)) for m_, c_ in d[d.server_bucket == "19:48-19:49"]["month"].value_counts().sort_index().items()))
    lines.append("sessions with the busiest bar NOT at 16:48-16:49 London, by month: " + "; ".join("%d: %d" % (int(m_), int(c_)) for m_, c_ in d[d.london_bucket == "other"]["month"].value_counts().sort_index().items()))
    lines.append("sessions by month: " + "; ".join("%d: %d" % (int(m_), int(c_)) for m_, c_ in d["month"].value_counts().sort_index().items()))
    f2 = OUT / ("settle_clock_%s_summary.txt" % rid)
    f2.write_text("\n".join(lines) + "\n", encoding="utf-8")
    runlog.finish_run(run, outputs=[str(f1), str(f2)], notes="structure only; m1 rules: %s" % (m1loader.M1_RULES,))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
