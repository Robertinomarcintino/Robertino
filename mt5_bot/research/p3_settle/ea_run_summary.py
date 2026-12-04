# -*- coding: utf-8 -*-
"""Summary of one Strategy Tester run of Mt5BotCloseVolume from the EA's own logs (sessions.tsv,
deals.tsv, run_info.tsv in the data repository). Reads no price bars. Usage:
    python3 research/p3_settle/ea_run_summary.py <folder of the collected run> <output folder>"""
import sys
from pathlib import Path

import pandas as pd


def load(folder):
    folder = Path(folder)
    s = pd.read_csv(folder / "sessions.tsv", sep="\t")
    d = pd.read_csv(folder / "deals.tsv", sep="\t")
    info = dict(pd.read_csv(folder / "run_info.tsv", sep="\t").values.tolist())
    ins = d[d.entry == 0].set_index("position_id")[["time", "type", "volume", "price"]]
    outs = d[d.entry == 1].groupby("position_id").agg(profit=("profit", "sum"), swap=("swap", "sum"),
                                                      comm=("commission", "sum"), xt=("time", "max"),
                                                      xprice=("price", "last"), xcomment=("comment", "last"))
    t = ins.join(outs, how="left")
    e = s[s.action.isin(["enter_long", "enter_short"])].copy()
    e["position_ticket"] = e.position_ticket.astype(int)
    keep = ["close_time", "d1_atr", "stop_distance_points", "sizing_distance_points", "spread_points_at_entry",
            "planned_risk_money", "stop_price", "spike_bar_time", "spike_ratio", "cluster_move_points",
            "swing_bar_time", "swing_price", "session_high", "session_low", "action"]
    t = t.join(e.set_index("position_ticket")[keep], how="left")
    pt = float(info["point"])
    usd_per_unit = float(info["tick_value"]) / float(info["tick_size"])     # money per 1.0 of price per lot
    t["year"] = pd.to_datetime(t.time, unit="s").dt.year
    t["net"] = t.profit + t.swap + t.comm
    t["risk_money"] = t.stop_distance_points * pt * t.volume * usd_per_unit
    t["R"] = t.net / t.risk_money
    t["spread_over_stop"] = t.spread_points_at_entry / t.stop_distance_points
    t["stop_D"] = t.stop_distance_points * pt / t.d1_atr
    t["spread_D"] = t.spread_points_at_entry * pt / t.d1_atr
    t["stopped"] = t.xcomment.astype(str).str.startswith("sl")
    t["hold_min"] = (t.xt - t.time) / 60.0
    s["year"] = pd.to_datetime(s.first_bar_time, unit="s").dt.year
    return s, t, info


def main():
    folder, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    s, t, info = load(folder)
    tag = Path(folder).name
    g = t.groupby("year").agg(trades=("R", "size"), win_rate=("net", lambda x: (x > 0).mean()), net_money=("net", "sum"),
                              mean_R=("R", "mean"), stopped_share=("stopped", "mean"),
                              median_spread_points=("spread_points_at_entry", "median"),
                              median_stop_points=("stop_distance_points", "median"),
                              median_spread_over_stop=("spread_over_stop", "median"),
                              median_stop_D=("stop_D", "median"), median_spread_D=("spread_D", "median"),
                              median_lots=("volume", "median"))
    g.to_csv(out / ("ea_%s_by_year.csv" % tag))
    a = pd.crosstab(s.year, s.action)
    a.to_csv(out / ("ea_%s_actions_by_year.csv" % tag))
    st = t[t.stopped]
    tot = {"trades": len(t), "win_rate": (t.net > 0).mean(), "net_money": t.net.sum(), "mean_R": t.R.mean(),
           "stopped_share": t.stopped.mean(), "swap_money": t.swap.sum(),
           "long_trades": int((t.type == 0).sum()), "long_mean_R": t[t.type == 0].R.mean(),
           "short_trades": int((t.type == 1).sum()), "short_mean_R": t[t.type == 1].R.mean(),
           "stopped_within_5_min_of_entry_share": (st.hold_min <= 5).mean(),
           "stopped_within_10_min_of_entry_share": (st.hold_min <= 10).mean(),
           "stopped_hold_min_median": st.hold_min.median(),
           "spread_points_q05": t.spread_points_at_entry.quantile(.05), "spread_points_median": t.spread_points_at_entry.median(),
           "spread_points_q95": t.spread_points_at_entry.quantile(.95),
           "start_balance": float(info["start_balance"]), "end_balance": float(info["end_balance"]),
           "ea_version": info["script_version"]}
    pd.Series(tot).to_csv(out / ("ea_%s_totals.csv" % tag), header=["value"])
    sp = t.groupby("year").spread_points_at_entry.agg(lambda x: "; ".join("%g:%d" % (k, v) for k, v in x.value_counts().head(3).items()))
    sp.to_csv(out / ("ea_%s_spread_values_by_year.csv" % tag))
    t.to_csv(out / ("ea_%s_trades.csv.gz" % tag))
    pd.set_option("display.width", 230); pd.set_option("display.max_columns", 40)
    print(g.round(3).to_string()); print(); print(pd.Series(tot).to_string()); print(); print(a.to_string()); print(); print(sp.to_string())


if __name__ == "__main__":
    main()
