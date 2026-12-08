# -*- coding: utf-8 -*-
"""Owner's question O-224: is it a fault of the stop that so many stopped trades end on the first candle after the entry?
Answer by comparison, one logged run. Not counted: no setup is tested.
  (1) RANDOM ENTRIES on the zone-1 (discovery) candles of every chart of the three lists (daily EX01, 4-hour EX02, 1-hour EX03): an entry event on about one candle in GAP
      (random candles after the warm-up, random side, fixed seed), filled at the close of that candle, stop 1.5 x ATR(14) from the fill, the next random event of the
      other side closes and reverses (the standard frame of the lists), the same costs; simulated by the engine's own kernel (engine.simulate).
  (2) THE SETUPS: the stored zone-1 trades of the standard frame of runs P3-0201, P3-0208, P3-0214 (no candle read for this part).
Measure, the same for both: of the trades that ended at the stop (stop or gap through the stop), the share whose stop was hit in the candle right after the entry
(exit time = entry time, as in part C of describe_against_luck.py); and the same as a share of all trades.
Usage: python -m research.p3_exact_audit.first_candle_stops"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.common import runlog            # noqa: E402
from research.p3_exact import data as DATA     # noqa: E402
from research.p3_exact import engine as E      # noqa: E402
from research.p3_exact import kernel as K      # noqa: E402

SCRIPT = "research/p3_exact_audit/first_candle_stops.py"
GAP = 10            # mean distance between random entry events, in candles
WARM = 50
SEED = 20261208
LISTS = {"D1": ("/home/user/exact_lists/EX01/units_EX01-A-D1-LONG.json", "P3-0201"),
         "H4": ("/home/user/exact_lists/EX02b/units_EX02-A-H4-LONG.json", "P3-0208"),
         "H1": ("/home/user/exact_lists/EX03c/units_EX03-A-H1-LONG.json", "P3-0214")}
EXIT = {"sides": "both", "opposite_exits": True, "own_exits": [], "state_exits": [], "stop": {"mode": "atr", "atr_len": 14, "mult": 1.5}, "target": {"mode": "none"}, "max_bars": 0}


def measure(reason_is_stop, t_entry, t_exit):
    st = np.asarray(reason_is_stop, bool)
    first = st & (np.asarray(t_exit) == np.asarray(t_entry))
    return {"trades": int(len(st)), "stopped": int(st.sum()), "stopped_on_first_candle": int(first.sum()),
            "share_of_stopped": float(first.sum() / st.sum()) if st.sum() else float("nan"), "share_of_all": float(first.sum() / len(st)) if len(st) else float("nan")}


def main():
    t0 = time.time()
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    tabs = HERE / "tables"
    outputs, rows = [], []
    try:
        rng = np.random.default_rng(SEED)
        for tf, (lst, rid) in LISTS.items():
            units = json.loads(Path(lst).read_text(encoding="utf-8"))["units"]
            insts = sorted({u["instrument"] for u in units})
            rs, te, tx = [], [], []
            for sym in insts:
                ch = DATA.prepare(sym, tf, "discovery")
                n = len(ch.t)
                if n < WARM + 20:
                    continue
                pick = rng.random(n) < 1.0 / GAP
                pick[:WARM + 1] = False
                pick[-1] = False
                side = rng.random(n) < 0.5
                lo, sh = pick & side, pick & ~side
                z = np.zeros(n, bool)
                tr, _ = E.simulate(ch, lo, sh, z, z, exit_rule=EXIT, atr=E.atr_of(ch, 14), warmup=WARM, fill_at="signal_close")
                rs.append(np.isin(tr["reason"], (K.R_STOP, K.R_GAP)))
                te.append(tr["t_entry"])
                tx.append(tr["t_exit"])
            m = measure(np.concatenate(rs), np.concatenate(te), np.concatenate(tx))
            rows.append({"candles": tf, "what": "random entries, zone-1 candles", "charts": len(insts), **m})
            std = {u["unit_id"] for u in units if u["exit"]["stop"]["mode"] == "atr" and u["exit"]["target"]["mode"] == "none"}
            tr = pd.read_csv(Path("runs") / rid / "tables" / "trades_all_units.csv.gz", comment="#", usecols=["unit_id", "t_entry", "t_exit", "exit_reason", "zone"])
            tr = tr[(tr["zone"] == 1) & tr["unit_id"].isin(std)]
            m = measure(tr["exit_reason"].isin(["stop", "gap_stop"]).to_numpy(), tr["t_entry"].to_numpy(), tr["t_exit"].to_numpy())
            rows.append({"candles": tf, "what": "setups of %s (standard stop), zone 1, stored trades" % rid, "charts": len(insts), **m})
        df = pd.DataFrame(rows)
        tag = "first_candle_stops_%s" % run.run_id
        df.to_csv(tabs / (tag + ".csv"), index=False)
        outputs.append(str(tabs / (tag + ".csv")))
        footer = runlog.figure_footer(run.run_id, dh, "zone-1 candles only (random entries); stored zone-1 trades of P3-0201, P3-0208, P3-0214")
        txt = df.round(4).to_string(index=False) + "\n\n" + footer + " | seed %d, one random entry event per %d candles on average\n" % (SEED, GAP)
        (tabs / (tag + ".txt")).write_text(txt, encoding="utf-8")
        outputs.append(str(tabs / (tag + ".txt")))
        runlog.finish_run(run, outputs, "ok", notes={"counted": False, "seed": SEED, "gap": GAP, "wall_seconds": round(time.time() - t0, 1)})
        print(run.run_id)
        print(txt)
    except Exception:
        runlog.finish_run(run, outputs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
