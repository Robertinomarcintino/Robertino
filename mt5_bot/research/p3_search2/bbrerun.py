# -*- coding: utf-8 -*-
"""Helpers of the broken-bar reruns (programme s3l, I-022): registry rows of a rerun are appended to the stage's registry
file with the prefix ``BB-`` on the variant id (a changed data rule is a new variant) and one summary row per run goes to
``reports/registry.csv``. Nothing here touches results."""
import hashlib
from pathlib import Path

import pandas as pd

PREFIX = "BB-"


def prefixed(reg: pd.DataFrame) -> pd.DataFrame:
    reg = reg.copy()
    reg["variant_id"] = [PREFIX + v for v in reg["variant_id"].astype(str)]
    return reg


def append_stage_registry(path, reg: pd.DataFrame) -> int:
    """Append ``reg`` (prefixed) to the stage registry file ``path`` (.csv or .csv.gz); earlier rows stay untouched."""
    path = Path(path)
    new = prefixed(reg).astype(str).replace("nan", "")
    if path.exists():
        old = pd.read_csv(path, dtype=str, keep_default_na=False)
        cols = list(old.columns)
        new = new.reindex(columns=cols, fill_value="")
        allr = pd.concat([old, new], ignore_index=True)
    else:
        allr = new
    assert allr["variant_id"].is_unique, "duplicate variant ids in %s" % path
    comp = "gzip" if path.suffix == ".gz" else None
    allr.to_csv(path, index=False, lineterminator="\n", compression=comp)
    return len(new)


def summary_row(variant_id, run_id, date, family, text, dh, n_defs, tf="H1;H4;D1"):
    return {"variant_id": variant_id, "run_id": run_id, "date": date, "phase": "3", "family": family,
            "rules_hash": hashlib.sha256(text.encode()).hexdigest(), "instrument_group": "bb-cells", "timeframe": tf,
            "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1",
            "n_trades": int(n_defs)}
