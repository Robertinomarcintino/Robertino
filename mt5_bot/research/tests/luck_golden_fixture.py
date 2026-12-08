# -*- coding: utf-8 -*-
"""R1 (round six): the list of OLD-frame fixture units and a function that runs it through ``run_level`` of whatever tree is on ``sys.path`` and returns the luck table. The golden file
``golden_luck_by_unit_c4353a8.csv`` was written by the code of commit c4353a8 (``python luck_golden_fixture.py ROOT OUT`` with ROOT = a checkout of that commit's ``mt5_bot``). Hand-made charts only."""
import json
import sys
import tempfile
from pathlib import Path


def build():
    from research.p3_exact import units as U
    from test_p3_exact_round2 import fixture_unit, hand_chart, loader_of, write_list
    base = [fixture_unit("EURUSD", "H1"), fixture_unit("GBPUSD", "D1", every=30, start=30, warmup=20), fixture_unit("USDJPY", "H1", every=25, start=30)]
    out = list(base)
    for sides, inst in (("long", "AUDUSD"), ("short", "NZDUSD")):                     # one-sided units: the exit rule carries the side
        d = fixture_unit(inst, "H1", every=35, start=35).to_dict()
        d["exit"] = {"sides": sides}
        out.append(U.Unit.from_dict(d))
    out.append(fixture_unit("USDCAD", "H4", every=20, start=30, warmup=20))
    charts = {("EURUSD", "H1"): hand_chart("EURUSD", "H1", 4000, 1), ("GBPUSD", "D1"): hand_chart("GBPUSD", "D1", 3000, 2), ("USDJPY", "H1"): hand_chart("USDJPY", "H1", 3500, 3),
              ("AUDUSD", "H1"): hand_chart("AUDUSD", "H1", 3500, 4), ("NZDUSD", "H1"): hand_chart("NZDUSD", "H1", 3500, 5), ("USDCAD", "H4"): hand_chart("USDCAD", "H4", 3000, 6)}
    return out, charts, loader_of, write_list


def run(tmp: Path):
    import pandas as pd
    from research.p3_exact import run_level as RL
    units, charts, loader_of, write_list = build()
    p, sha = write_list(tmp, units, name="golden_list.json")
    out = RL.run_level(p, sha, tmp / "runs", unit_loader=loader_of(charts), n_sets=12, log=lambda *_: None, afford=lambda s, tf: True, smoke=True)
    tab = Path(out["run_dir"]) / "tables"
    f = tab / "luck_by_unit.csv"
    return pd.read_csv(f, comment="#")


if __name__ == "__main__":
    root, outp = Path(sys.argv[1]), Path(sys.argv[2])
    sys.path.insert(0, str(root / "research" / "tests"))
    sys.path.insert(0, str(root))
    with tempfile.TemporaryDirectory() as td:
        df = run(Path(td))
    outp.write_text("# luck_by_unit written by the code of commit c4353a8 (R1 golden)\n" + df.to_csv(index=False, lineterminator="\n"), encoding="utf-8")
    print(len(df), "rows ->", outp)
