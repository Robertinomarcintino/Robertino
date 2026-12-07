# -*- coding: utf-8 -*-
"""Check of a finished s3bb run from its stored trades, as one logged run. Nothing is counted toward N and NO candle is read: only the run's per-trade file and its by-period table.
(1) per definition and period: trades, mean R after costs, weekly t (weeks Monday to Sunday of the entry, at least 10 weeks) and the pass rule recomputed with pandas and compared with the table;
(2) rules that every stored trade must obey, checked on the trade's own fields.
The comparison of every trade with the independently written second build was made inside the checked run itself (its table second_build_comparison).
Usage: python research/p3_settle/audit_bb_stats.py <run id of the checked run>"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.common import m1loader, runlog   # noqa: E402

SCRIPT = "research/p3_settle/audit_bb_stats.py"
B1, B2 = 1640995200, 1669852800               # 2022-01-01, 2022-12-01


def main():
    rid = sys.argv[1]
    t0 = time.time()
    T = HERE / "tables"
    tr = pd.read_csv(T / ("bb_%s_trades_all_definitions.csv.gz" % rid), comment="#")
    bp = pd.read_csv(T / ("bb_%s_definitions_by_period.csv.gz" % rid), comment="#")
    dh = m1loader.m1_data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export_m1")
    out = []
    try:
        week = pd.to_datetime(tr["entry_time"], unit="s").dt.to_period("W-SUN")
        ws = tr.assign(week=week).groupby(["variant_id", "period", "week"], sort=False)["R"].sum()
        g = ws.groupby(level=[0, 1])
        wk = pd.DataFrame({"weeks": g.size(), "wm": g.mean(), "wsd": g.std(ddof=1)})
        wk["t_a"] = wk["wm"] / (wk["wsd"] / np.sqrt(wk["weeks"]))
        wk.loc[(wk["weeks"] < 10) | ~(wk["wsd"] > 0), "t_a"] = np.nan
        a = tr.groupby(["variant_id", "period"])["R"].agg(n_a="size", mean_a="mean").join(wk).reset_index()
        m = bp.merge(a, on=["variant_id", "period"], how="left")
        m["n_a"] = m["n_a"].fillna(0).astype(int)
        w = m[m["n_a"] > 0]
        pass_a = (m["n_a"] >= 60) & (m["mean_a"] > 0) & (m["t_a"] >= 2.0)
        pass_r = m["passes_period_rule"].astype(str).str.lower().eq("true")
        res = {"definition_periods": int(len(m)), "trade_count_differs": int((m["n_a"] != m["n"].astype(int)).sum()),
               "mean_r_largest_abs_difference": float((w["mean_a"] - w["mean_R_net"].astype(float)).abs().max()),
               "weekly_t_largest_abs_difference": float((w["t_a"] - w["weekly_t_net"].astype(float)).abs().max()),
               "pass_flag_differs": int((pass_a.to_numpy() != pass_r.to_numpy()).sum()), "definition_periods_passing_recomputed": int(pass_a.sum())}
        tol = lambda x, y: np.abs(x - y) > 1e-9 * (1.0 + np.abs(y))        # noqa: E731
        mirror = tr["variant_id"].str.startswith("SBBM")
        per = np.where(tr["t_p"] < B1, 1, np.where(tr["t_p"] < B2, 2, 3))
        st, tg = tr["exit_reason"].eq("stop"), tr["exit_reason"].eq("target")
        chk = {"trades": int(len(tr)),
               "one R is not 2.2% of the fill": int(tol(tr["one_R"], 0.022 * tr["fill"]).sum()),
               "R is not net / one R": int(tol(tr["R"], tr["net"] / tr["one_R"]).sum()),
               "net is not gross - spread - commission - financing": int(tol(tr["net"], tr["gross"] - tr["spread_cost"] - tr["comm_cost"] - tr["fin_cost"]).sum()),
               "entry time is not the close of the spike candle": int((tr["entry_time"] != tr["t_p"] + 60).sum()),
               "side is not the colour (counted) / against it (mirror)": int((tr["side"] != np.where(mirror, -tr["colour"], tr["colour"])).sum()),
               "period does not fit the date of the spike candle": int((tr["period"].to_numpy() != per).sum()),
               "exit candle not after the spike candle": int((tr["exit_bar_time"] <= tr["t_p"]).sum()),
               "more than one trade of a definition in one session": int(tr.duplicated(["variant_id", "q"]).sum()),
               "stop exit not at the stop level": int(tol(tr.loc[st, "exit_price"], tr.loc[st, "stop_level"]).sum()),
               "target exit not at the target level": int(tol(tr.loc[tg, "exit_price"], tr.loc[tg, "target_level"]).sum()),
               "buy stop level is not fill x 0.978 / sell fill x 1.022": int(tol(tr["stop_level"], tr["fill"] * np.where(tr["side"] > 0, 0.978, 1.022)).sum()),
               "trade or spike candle from 2025-12-01 on": int(((tr["t_p"] >= m1loader.SEALED_FROM) | (tr["exit_bar_time"] >= m1loader.SEALED_FROM)).sum()),
               "longest time from spike candle to exit candle, days": float(((tr["exit_bar_time"] - tr["t_p"]) / 86400.0).max())}
        rows = [{"part": "statistics", "item": k, "value": v} for k, v in res.items()] + [{"part": "trade rules", "item": k, "value": v} for k, v in chk.items()]
        p = T / ("bb_audit_%s_of_%s.csv" % (run.run_id, rid))
        pd.DataFrame(rows).to_csv(p, index=False)
        out.append(str(p))
        runlog.finish_run(run, out, "ok", notes={"checked_run": rid, "counted": False, "candles_read": False, "wall_seconds": round(time.time() - t0, 1), **res, **chk})
        print(run.run_id)
        print(pd.DataFrame(rows).to_string(index=False))
    except BaseException:
        runlog.finish_run(run, out, "crashed", notes={})
        raise


if __name__ == "__main__":
    main()
