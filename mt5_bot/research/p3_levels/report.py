# -*- coding: utf-8 -*-
"""Tables, figures and findings.md of the level census, built only from the logged result tables."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_levels import levels as Lv  # noqa: E402

TABLES, FIGURES = HERE / "tables", HERE / "figures"
HEADLINE = [("group:H1|fx_major_minor", "H1 forex majors and minors"), ("group:H1|index", "H1 indices"),
            ("group:D1|share_us", "D1 US shares")]
COL = {"above": "#1b7837", "below": "#b2182b", "not different": "#7f7f7f"}


def read_table(path):
    opener = {"compression": "gzip"} if str(path).endswith(".gz") else {}
    with open(path, "rb") as fh:
        head = fh.readline() if not opener else None
    df = pd.read_csv(path, skiprows=1, **opener)
    return df


def meta(part):
    return json.loads((TABLES / ("_meta_p%d.json" % part)).read_text(encoding="utf-8"))


def md_table(df, fmt=None):
    fmt = fmt or {}
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if c in fmt and isinstance(v, (int, float, np.floating, np.integer)) and np.isfinite(v):
                cells.append(fmt[c] % v)
            elif isinstance(v, (float, np.floating)):
                cells.append("" if not np.isfinite(v) else "%.3f" % v)
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def pm(x):
    return "%+.3f" % x if np.isfinite(x) else ""


def interval_text(lo, hi):
    return "[%+.3f, %+.3f]" % (lo, hi) if np.isfinite(lo) else ""


def answer_table(df, sid):
    d = df[(df.scope_id == sid)].copy()
    d = d.sort_values("bounce12_ex", ascending=False)
    out = pd.DataFrame({
        "level type": d["type"],
        "events": d["n_real"].astype(int),
        "bounce share at level (N=12)": d["bounce12_real"].map(lambda x: "%.3f" % x),
        "at arbitrary lines": d["bounce12_arb"].map(lambda x: "%.3f" % x),
        "difference": d["bounce12_ex"].map(pm),
        "90% bootstrap interval": [interval_text(a, b) for a, b in zip(d["bounce12_lo"], d["bounce12_hi"])],
        "N=48 difference": d["bounce48_ex"].map(pm),
        "half 1 / half 2 (N=12)": ["%s / %s" % (pm(a), pm(b)) for a, b in zip(d["bounce12_ex_h0"], d["bounce12_ex_h1"])],
        "same sign in both halves (12 / 48)": ["%s / %s" % ("yes" if a else "no", "yes" if b else "no")
                                            for a, b in zip(d["same_halves_bounce12"], d["same_halves_bounce48"])],
        "verdict (12 / 48)": ["%s / %s" % (a, b) for a, b in zip(d["verdict_bounce12"], d["verdict_bounce48"])],
    })
    return out


def counts_table(df, scopes):
    rows = []
    for sc, sid in scopes:
        d = df[df.scope_id == sid]
        if len(d) == 0:
            continue
        r = {"scope": sid, "level types": len(d), "events (real)": int(d["n_real"].sum())}
        for k, nm in (("bounce12", "N=12"), ("bounce48", "N=48")):
            v = d["verdict_" + k].value_counts()
            r["above / not different / below (%s)" % nm] = "%d / %d / %d" % (v.get("above", 0),
                                                                              v.get("not different", 0), v.get("below", 0))
        rows.append(r)
    return pd.DataFrame(rows)


def dot_plot(df, sid, title, path, foot, key="bounce12"):
    d = df[df.scope_id == sid].sort_values(key + "_ex")
    fig, ax = plt.subplots(figsize=(7.5, 0.22 * len(d) + 1.8))
    y = np.arange(len(d))
    cols = [COL[v] for v in d["verdict_" + key]]
    ax.hlines(y, d[key + "_lo"], d[key + "_hi"], color=cols, lw=1.6)
    ax.scatter(d[key + "_ex"], y, c=cols, s=18, zorder=3)
    ax.axvline(0, color="k", lw=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels(d["type"], fontsize=7)
    ax.set_xlabel("excess bounce share over arbitrary lines (N=%s), 90%% bootstrap interval" % key[-2:])
    ax.set_title(title, fontsize=10)
    fig.text(0.01, 0.005, foot, fontsize=5.5, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(path, dpi=130)
    plt.close(fig)


def half_scatter(df, path, foot):
    fig, ax = plt.subplots(figsize=(6, 6))
    for (sid, nm), c in zip(HEADLINE, ("#2166ac", "#e08214", "#1b7837")):
        d = df[df.scope_id == sid]
        ax.scatter(d["bounce12_ex_h0"], d["bounce12_ex_h1"], s=16, c=c, label=nm, alpha=0.8)
    lim = float(np.nanmax(np.abs(df[df.scope_id.isin([s for s, _ in HEADLINE])][["bounce12_ex_h0", "bounce12_ex_h1"]].to_numpy()))) * 1.1
    ax.plot([-lim, lim], [-lim, lim], color="grey", lw=0.8)
    ax.axhline(0, color="k", lw=0.6)
    ax.axvline(0, color="k", lw=0.6)
    ax.set_xlabel("excess bounce share, first half of each instrument's history (N=12)")
    ax.set_ylabel("second half")
    ax.legend(fontsize=8)
    ax.set_title("Excess over arbitrary lines: first half against second half", fontsize=10)
    fig.text(0.01, 0.005, foot, fontsize=5.5, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(path, dpi=130)
    plt.close(fig)


def ranking_tables(df):
    d = df[df.scope == "class"].copy()
    d["rank_bounce12"] = d.groupby("scope_id")["bounce12_ex"].rank(ascending=False, method="first").astype(int)
    keep = ["scope_id", "rank_bounce12", "type", "n_real", "bounce12_real", "bounce12_arb", "bounce12_ex", "bounce12_lo",
            "bounce12_hi", "bounce48_ex", "bounce12_ex_h0", "bounce12_ex_h1", "verdict_bounce12", "verdict_bounce48"]
    return d.sort_values(["scope_id", "rank_bounce12"])[keep]


def reliable_table(df):
    d = df[df.scope.isin(["class", "group"])]
    m = (d["verdict_bounce12"] != "not different") | (d["verdict_bounce48"] != "not different")
    keep = ["scope", "scope_id", "type", "n_real", "bounce12_ex", "bounce12_lo", "bounce12_hi", "bounce48_ex",
            "bounce48_lo", "bounce48_hi", "bounce12_ex_h0", "bounce12_ex_h1", "bounce48_ex_h0", "bounce48_ex_h1",
            "verdict_bounce12", "verdict_bounce48"]
    return d[m][keep].sort_values(["scope_id", "verdict_bounce12", "bounce12_ex"])


def part1(df, mt):
    foot = mt["footer"]
    for (sid, nm), fn in zip(HEADLINE, ("fig1_excess_H1_fx.png", "fig2_excess_H1_index.png", "fig3_excess_D1_shares.png")):
        dot_plot(df, sid, "%s: excess bounce share by level type (N=12)" % nm, FIGURES / fn, foot)
    half_scatter(df, FIGURES / "fig4_halves_scatter.png", foot)
    hdr = "# " + mt["header"] + "\n"
    ans = {sid: answer_table(df, sid) for sid, _ in HEADLINE}
    for sid, t in ans.items():
        (TABLES / ("c_answer_%s.csv" % sid.replace("|", "_").replace(":", "_"))).write_text(hdr + t.to_csv(index=False, lineterminator="\n"), encoding="utf-8")
    ranking_tables(df).to_csv(TABLES / "c_ranking.csv", index=False, float_format="%.6g", lineterminator="\n")
    _prepend(TABLES / "c_ranking.csv", hdr)
    rel = reliable_table(df)
    rel.to_csv(TABLES / "c_reliable.csv", index=False, float_format="%.6g", lineterminator="\n")
    _prepend(TABLES / "c_reliable.csv", hdr)
    scopes = [("class", s) for s in sorted(df[df.scope == "class"].scope_id.unique())] + \
             [("group", s) for s in sorted(df[df.scope == "group"].scope_id.unique())]
    cnt = counts_table(df, scopes)
    cnt.to_csv(TABLES / "c_verdict_counts.csv", index=False, lineterminator="\n")
    _prepend(TABLES / "c_verdict_counts.csv", hdr)

    L = []
    L.append("# Level census: how price behaves at levels, against arbitrary lines\n")
    L.append("Programme `library/00_phase3_programme.md` section 3d (fixed). Descriptive only: no trading rule, no entry or exit, "
             "no costs, nothing counts toward N. Discovery data only, stage-1 cells on H1, H4 and D1 (D-034 history rules).\n")
    L.append("**Run %s | data %s | %s | %d cells, %d instruments, %s bars | bootstrap: %d resamples of ISO weeks, seed %d (labelled as bootstrap everywhere).**\n"
             % (mt["run_id"], mt["data_hash"][:16], mt["date_range"], mt["n_cells"], mt["n_instruments"],
                "{:,}".format(mt["n_bars"]), 500, mt["seed"]))
    L.append("## 1. Plain answer\n")
    L.append("Read: a test is a bar that comes to a level (previous close more than 0.25 A beyond it, the bar's extreme within "
             "0.1 A of it). *Bounce share* = of the tests that resolve within N bars, the share that first move 1 A away from the "
             "level rather than 1 A through it (a bar that does both counts as a break). *Arbitrary lines* = the same level moved "
             "by +1.37 A and by -1.37 A, run through identical code, compared side by side (see decision 6). *Difference* = level "
             "minus arbitrary lines; interval = 90% bootstrap over ISO weeks. Verdict *above* / *below* needs the same sign in both "
             "halves of the history AND an interval that excludes zero; everything else is *not different*. Sorted by the N=12 "
             "difference. Level types: see the key at the end of this section.\n")
    for sid, nm in HEADLINE:
        t = df[df.scope_id == sid]
        L.append("### %s (%s)\n" % (nm, sid))
        L.append("Events pooled over %d level types; verdicts N=12: %s; N=48: %s.\n" % (
            len(t), _vc(t["verdict_bounce12"]), _vc(t["verdict_bounce48"])))
        L.append(md_table(ans[sid]) + "\n")
    L.append("**Level type key.** EMAn / SMAn: average of n bars of the timeframe; EMAnx4 / x24: of bars 4 / 24 times longer; "
             "VWAP_day / week / month: anchored VWAP, VWAP_day_p2sd / m2sd: day VWAP +/- 2 standard deviations; PDH, PDL, PDC: previous "
             "day high, low, close; DayOpen: today's open; PWH, PWL, PWC / PMH, PML: previous week / month; AsiaH, AsiaL: 00:00-08:59 "
             "range; Round: round numbers; HHn / LLn: highest high / lowest low of the previous n bars; MT: multi-touch level; "
             "MTx: multi-touch across the timeframe, x4 and x24; VN1d / VN5d: volume node of the previous day / 5 days; Mid24: "
             "midpoint of the last swing high and low of x24 bars.\n")
    L.append("## 2. How many level types are above, not different from, or below arbitrary lines\n")
    L.append(md_table(cnt) + "\n")
    L.append("With about 48 level types per scope and a 90% interval, roughly 2 to 3 types per scope would land above and "
             "as many below by chance alone even if no level differed from an arbitrary line; the sign-in-both-halves rule removes "
             "about three quarters of those, so about 1 per side per scope can still be chance. Scopes are not independent "
             "(the pooled scopes contain their cells; neighbouring level types share events).\n")
    L.append("Tables: `tables/c_verdict_counts.csv`, `tables/c_reliable.csv` (all level types classed above or below in a pooled scope), "
             "`tables/c_ranking.csv` (ranking per timeframe and asset class), `tables/c_results.csv.gz` (every number, every scope: "
             "cell, timeframe and group, timeframe and asset class).\n")
    L.append("## 3. Ranking per timeframe and asset class (top and bottom 5 by N=12 excess)\n")
    rk = ranking_tables(df)
    for sid, d in rk.groupby("scope_id"):
        top = d.head(5)
        bot = d.tail(5)
        s = pd.concat([top, bot.iloc[::-1]]).drop_duplicates()
        L.append("**%s** (%d level types, %s events at the real levels)\n" % (sid, len(d), "{:,}".format(int(d["n_real"].sum()))))
        t = pd.DataFrame({"rank": s["rank_bounce12"], "level type": s["type"], "events": s["n_real"].astype(int),
                          "difference N=12": s["bounce12_ex"].map(pm),
                          "interval": [interval_text(a, b) for a, b in zip(s["bounce12_lo"], s["bounce12_hi"])],
                          "difference N=48": s["bounce48_ex"].map(pm),
                          "verdict (12 / 48)": ["%s / %s" % (a, b) for a, b in zip(s["verdict_bounce12"], s["verdict_bounce48"])]})
        L.append(md_table(t) + "\n")
    L.append("## 4. Detail per family (headline scopes)\n")
    fam = Lv.FAMILY_NAMES
    for sid, nm in HEADLINE:
        t = df[df.scope_id == sid].copy()
        L.append("### %s\n" % nm)
        L.append("Per level type, real level against arbitrary lines (side-matched): share of test bars closing back on the side "
                 "price came from; mean signed move after 12 bars (A, positive = away from the level) with its 90%% bootstrap "
                 "interval for the difference; mean maximum favourable / adverse move within 12 bars (A); excess bounce share "
                 "(N=12) with / against the higher-timeframe trend and for support / resistance tests. Events with no trend "
                 "(neither) are not shown here but are in `c_results.csv.gz`.\n")
        for fid in "12345678":
            tf_ = t[t.family == fid]
            if len(tf_) == 0:
                continue
            L.append("*Family %s: %s*\n" % (fid, fam[int(fid)]))
            dd = pd.DataFrame({
                "type": tf_["type"], "events": tf_["n_real"].astype(int),
                "close back": ["%.3f / %.3f" % (a, b) for a, b in zip(tf_["closeback_real"], tf_["closeback_arb"])],
                "signed move 12": ["%+.3f / %+.3f" % (a, b) for a, b in zip(tf_["signed12_real"], tf_["signed12_arb"])],
                "diff [interval]": ["%s %s" % (pm(e), interval_text(lo, hi)) for e, lo, hi in
                                    zip(tf_["signed12_ex"], tf_["signed12_lo"], tf_["signed12_hi"])],
                "fav / adv 12 (level)": ["%.2f / %.2f" % (a, b) for a, b in zip(tf_["fav12_real"], tf_["adv12_real"])],
                "fav / adv 12 (arb)": ["%.2f / %.2f" % (a, b) for a, b in zip(tf_["fav12_arb"], tf_["adv12_arb"])],
                "bounce diff with / against": ["%s / %s" % (pm(a), pm(b)) for a, b in
                                               zip(tf_["bounce12_ex_with"], tf_["bounce12_ex_against"])],
                "support / resistance": ["%s / %s" % (pm(a), pm(b)) for a, b in
                                         zip(tf_["bounce12_ex_support"], tf_["bounce12_ex_resistance"])]})
            L.append(md_table(dd) + "\n")
    return L


def _vc(s):
    v = s.value_counts()
    return "%d above / %d not different / %d below" % (v.get("above", 0), v.get("not different", 0), v.get("below", 0))


def _prepend(path, hdr):
    txt = Path(path).read_text(encoding="utf-8")
    Path(path).write_text(hdr + txt, encoding="utf-8")


NOT_SHOWN = """## What is NOT shown

- No costs: spreads, commission and financing are not applied. A bounce share above the arbitrary lines is not a profit.
- No entries, exits, stops or position sizing: bounce and break are price events measured from a level, not trades. Nothing here is a trading rule or a recommendation to trade.
- Tick volume is the number of price changes in the bar, not traded volume; VWAP and volume nodes are weighted by it.
- Bars cannot show the order of moves inside a bar: on H1, H4 and D1 a bar that reaches both +1 A and -1 A is counted as a break by rule, and the real order is unknown. The share of such bars grows with the timeframe.
- The 1 A threshold, the 12 and 48 bar windows, the 0.25 A / 0.1 A test bands and the 1.37 A shift are one fixed choice each; other choices were not tried.
- Where price meets a real level (an average, a prior-day extreme) it is usually in a different state from where it meets a line 1.37 A away (a line 1.37 A from the level is reached after a bigger move). A difference to the arbitrary lines therefore mixes the level itself with the state of the market when it is tested; it does not isolate the level.
- Superseded runs (not used for any number here): P3-0030 and P3-0031 (scope ids of group and asset-class scopes collided in the table; same numbers), P3-0034 (analysis bug in the half-split of part 2). P3-0035 (part 2: the zone edge w was added in price units instead of A, so every zone-width number was wrong; volume, rejection and overshoot were unaffected but are rerun too). The numbers come from P3-0032 (part 1) and P3-0036 (part 2).
- Levels are held fixed after the test bar (moving averages and VWAP move afterwards).
- Arbitrary lines at +/-1.37 A are other lines on the chart, not "no level": prices near them are not free of other levels. The comparison says whether a level behaves differently from a line a bit further up or down, not from nothing.
- Overlapping tests (nearby events of the same instrument, and the same price event seen by several level types) are not independent; the week-block bootstrap treats whole weeks as units, so it respects the overlap within a week and the dependence across instruments in a week, but not longer-range dependence.
- Descriptive means and shares in many level types and scopes: some verdicts will be chance (see section 2).
- Data: stage-1 cells and D-034 rules, discovery period only (long track to 2018-12-31, recent track to 2021-12-31). Nothing from validation or the sealed period.
"""


def decisions_text():
    L = ["## Decisions the specification left open (all applied everywhere, none tuned after results)\n"]
    for i, d in enumerate(Lv.DECISIONS, 1):
        L.append("%d. %s" % (i, d))
    return "\n".join(L) + "\n"


def assemble(parts_md):
    return "\n".join(parts_md)


# ----------------------------------------------------------------------------------------------
# census part 2: zones and volume
# ----------------------------------------------------------------------------------------------
def overshoot_figure(ov, path, foot):
    fig, axes = plt.subplots(1, 2, figsize=(11, 8.5), sharex=True)
    for ax, (sid, nm) in zip(axes, (("group:H1|fx_major_minor", "H1 forex majors and minors"), ("group:H1|index", "H1 indices"))):
        d = ov[ov.scope_id == sid].sort_values("real_p90")
        y = np.arange(len(d))
        for col, mk in (("p75", "s"), ("p90", "o"), ("p95", "^")):
            ax.scatter(d["real_" + col], y, marker=mk, s=22, color="#2166ac", label="level " + col, zorder=3)
            ax.scatter(d["arb_" + col], y, marker=mk, s=22, facecolors="none", edgecolors="#b2182b", label="arbitrary " + col)
        ax.set_yticks(y)
        ax.set_yticklabels(d["type"], fontsize=7)
        ax.set_title("%s: depth through the level before a bounce (A)" % nm, fontsize=9)
        ax.set_xlabel("overshoot in A (75th, 90th, 95th percentile; tests that end as a bounce within 48 bars)")
        ax.grid(axis="x", lw=0.3)
    h, lab = axes[0].get_legend_handles_labels()
    axes[0].legend(h[:6], lab[:6], fontsize=7, loc="lower right")
    fig.text(0.01, 0.005, foot, fontsize=5.5, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(path, dpi=130)
    plt.close(fig)


def _split_verdict(r, sp):
    lo, hi = r["nb12_lo_did"], r["nb12_hi_did"]
    h0, h1 = r["nb12_did_h0"], r["nb12_did_h1"]
    if not np.isfinite(lo):
        return "n/a"
    if lo > 0 and h0 > 0 and h1 > 0:
        return "higher"
    if hi < 0 and h0 < 0 and h1 < 0:
        return "lower"
    return "no change"


def _cnt(s):
    if s is None:
        return "n/a"
    v = s.value_counts()
    return "%d higher / %d no change / %d lower" % (v.get("higher", 0), v.get("no change", 0), v.get("lower", 0))


def part2(mt, mt1):
    foot = mt["footer"]
    zr = read_table(TABLES / "z_zone_width.csv.gz")
    ov = read_table(TABLES / "z_overshoot.csv.gz")
    vr = read_table(TABLES / "z_volume_rejection.csv.gz")
    overshoot_figure(ov, FIGURES / "fig5_overshoot_percentiles.png", foot)
    hdr = "# " + mt["header"] + "\n"
    vr["verdict_nb12"] = [_split_verdict(r, r["split"]) for _, r in vr.iterrows()]
    vr.to_csv(TABLES / "z_volume_rejection_verdicts.csv", index=False, float_format="%.6g", lineterminator="\n")
    _prepend(TABLES / "z_volume_rejection_verdicts.csv", hdr)
    L = []
    L.append("## Zones and volume (census part 2)\n")
    L.append("Programme v1.8, paragraph 'Zones and volume'. **Run %s | data %s | %s | %d cells, %d instruments | bootstrap: 500 "
             "resamples of ISO weeks, seed %d (labelled).** Same level families, cells, timeframes, arbitrary lines "
             "(+/-1.37 A), halves and bootstrap as part 1 (run %s). Descriptive, no costs, not counted toward N. "
             "Tables: `z_zone_width.csv.gz`, `z_overshoot.csv.gz`, `z_volume_rejection.csv.gz` (+ `_verdicts.csv`); figure: "
             "`fig5_overshoot_percentiles.png`. Events in part 2 need 49 bars after the test bar (one more than part 1), "
             "so event counts differ from part 1 by a handful of end-of-series events.\n" %
             (mt["run_id"], mt["data_hash"][:16], mt["date_range"], mt["n_cells"], mt["n_instruments"], mt["seed"], mt1["run_id"]))
    L.append("**How to read.** *Zone half-width w*: a test needs the previous close more than w + 0.15 A beyond the level and the bar's "
             "extreme inside the zone; bounce = reaching the zone edge + 1 A on the side price came from before the far zone edge - 1 A; "
             "a bar that does both counts as a break. In one sentence: the w = 0.1 zone uses exactly the main event, but its targets are L +/- 1.1 A instead of L +/- 1 A, so its shares differ from part 1 (e.g. EURUSD H1 EMA9 0.636 against 0.613 for the same 13,882 events); the zone excess is a different, wider-target measure and need not equal the part-1 excess. *Overshoot*: for main-definition tests that end as a bounce within 48 bars, the "
             "deepest penetration through the level (A) before the bounce target was reached. *w90* = smallest tested half-width "
             "(0.1, 0.25, 0.5 A) that is at least the 90th percentile of the overshoot at the real levels ('>0.5' if none). "
             "*Volume / rejection*: test bar tick volume over the mean of the 20 bars before (below 1, 1 to 2, 2 or more) and "
             "rejection = the test bar closes in the third of its range away from the level; both known only at the test bar's close, so "
             "outcomes run from the open of the next bar (thresholds still L +/- 1 A); tests already decided inside the test bar are "
             "excluded from these shares and counted separately. *Effect* = [bounce share of the split minus that of all undecided "
             "tests] at the level, minus the same at the arbitrary lines (difference of differences, side-matched); 'higher' / 'lower' "
             "need the 90% bootstrap interval to exclude zero and the same sign in both halves, otherwise 'no change'.\n")
    rows = []
    for sid in sorted(vr[vr.scope.isin(["class"])].scope_id.unique()) + [h for h, _ in HEADLINE]:
        v_ = vr[vr.scope_id == sid]
        o_ = ov[ov.scope_id == sid]
        r = {"scope": sid, "level types": len(o_), "w90 > 0.5 A": int((o_["zone_half_width_90"].astype(str) == ">0.5").sum())}
        for sp, lab in (("vol>=2", "volume >= 2"), ("vol<1", "volume < 1"), ("reject", "rejection")):
            q = v_[v_.split == sp]["verdict_nb12"].value_counts()
            r[lab + ": higher / no change / lower"] = "%d / %d / %d" % (q.get("higher", 0), q.get("no change", 0), q.get("lower", 0))
        rows.append(r)
    L.append("### Counts of level types by scope\n")
    L.append(md_table(pd.DataFrame(rows)) + "\n")
    L.append("The overshoot of real levels is about the same as that of the arbitrary lines (see the 90th percentile columns and "
             "`fig5_overshoot_percentiles.png`): where price turns, it goes about as far through a level as through a line "
             "1.37 A away. With a 1 A target on the far side, w90 is above 0.5 A for every level type in the headline scopes unless "
             "stated otherwise in the table.\n")
    for sid, nm in HEADLINE:
        o = ov[ov.scope_id == sid].set_index("type")
        z = zr[zr.scope_id == sid]
        v = vr[vr.scope_id == sid]
        rows = []
        for t in list(o.index):
            r = {"level type": t, "tests": int(o.loc[t, "real_n"]), "no penetration": "%.2f" % o.loc[t, "real_share_none"],
                 "median": "%.2f" % o.loc[t, "real_median"], "p75": "%.2f" % o.loc[t, "real_p75"],
                 "p90": "%.2f" % o.loc[t, "real_p90"], "p95": "%.2f" % o.loc[t, "real_p95"],
                 "arbitrary p90": "%.2f" % o.loc[t, "arb_p90"], "w90": o.loc[t, "zone_half_width_90"]}
            for w in (0.1, 0.25, 0.5):
                zz = z[(z.type == t) & (np.isclose(z.half_width_A, w))]
                r["bounce diff w=%.2f" % w] = pm(zz["bounce12_ex"].iloc[0]) if len(zz) else ""
            for sp, lab in (("vol>=2", "volume >= 2"), ("reject", "rejection")):
                vv = v[(v.type == t) & (v.split == sp)]
                if len(vv):
                    q = vv.iloc[0]
                    r[lab + ": effect [interval]"] = "%s %s" % (pm(q["nb12_did"]), interval_text(q["nb12_lo_did"], q["nb12_hi_did"]))
                    r[lab] = q["verdict_nb12"]
            rows.append(r)
        tab = pd.DataFrame(rows)
        L.append("### %s\n" % nm)
        wc = tab["w90"].astype(str).value_counts()
        L.append("Zone half-width containing 90%% of the turns (w90): %s. Volume 2 or more: %s. Rejection close: %s (effect on the "
                 "N=12 bounce share from the next open, level against arbitrary lines).\n" % (
                     ", ".join("%s: %d types" % (k, wc[k]) for k in wc.index),
                     _cnt(tab.get("volume >= 2")), _cnt(tab.get("rejection"))))
        L.append(md_table(tab) + "\n")
    return L


def main():
    mt1 = meta(1)
    df = read_table(TABLES / "c_results.csv.gz")
    L = part1(df, mt1)
    if (TABLES / "_meta_p2.json").exists():
        mt2 = meta(2)
        if mt2["run_id"] != mt1["run_id"]:
            L += part2(mt2, mt1)
    L.append(NOT_SHOWN)
    L.append(decisions_text())
    (HERE / "findings.md").write_text("\n".join(L), encoding="utf-8")
    print("findings.md written,", len("\n".join(L)), "characters")


if __name__ == "__main__":
    main()
