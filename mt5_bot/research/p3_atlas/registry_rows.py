# -*- coding: utf-8 -*-
"""Registry rows for the yardstick runs (PLAN s6: every variant counts toward N). One row per
(definition x group x timeframe), leg 'both', period discovery. Equity-based columns are left empty
(screening trades only; the event-driven simulator is the authority) and passes_gates is empty."""
import csv
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402

REGISTRY = C.MT5 / "reports" / "registry.csv"


def build_rows(y_df: pd.DataFrame, definitions: dict, run_id: str, data_hash: str, date: str) -> list:
    d = y_df[y_df["leg"] == "both"]
    rows = []
    for r in d.sort_values(["tf", "track", "group", "yardstick"]).to_dict("records"):
        rows.append({
            "variant_id": "%s-%s-%s:%s" % (r["yardstick"], r["tf"], r["track"], r["group"]),
            "run_id": run_id, "date": date, "phase": "3", "family": "yardstick",
            "rules_hash": C.sha256_text(definitions[r["yardstick"]]),
            "instrument_group": "%s:%s" % (r["track"], r["group"]), "timeframe": r["tf"], "direction": "both",
            "period": "discovery", "data_hash": data_hash[:16], "cost_model": "cm-mt5-0.1",
            "n_trades": int(r["n_trades"]), "win_rate": "%.6g" % r["win_rate"],
            "profit_factor": "%.6g" % r["profit_factor"], "reward_risk": "%.6g" % r["reward_risk"],
            "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    return rows


def append(rows: list, path=REGISTRY) -> int:
    path = Path(path)
    with open(path, newline="", encoding="utf-8") as f:
        head = next(csv.reader(f))
        text = path.read_text(encoding="utf-8")
    existing = {(r["variant_id"], r["run_id"]) for r in csv.DictReader(text.splitlines())}
    new = [r for r in rows if (r["variant_id"], r["run_id"]) not in existing]
    if not new:
        return 0
    with open(path, "a", newline="", encoding="utf-8") as f:
        if not text.endswith("\n"):
            f.write("\n")
        w = csv.DictWriter(f, fieldnames=head, lineterminator="\n")
        for r in new:
            w.writerow({k: r.get(k, "") for k in head})
    return len(new)
