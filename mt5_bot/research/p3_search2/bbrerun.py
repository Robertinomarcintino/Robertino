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


# ------------------------------------------------------------------------------------------
# comparison of a rerun with the published run (read-only on the published tables)
# ------------------------------------------------------------------------------------------
import numpy as np  # noqa: E402

CELLS_BB = [("D1", "long", "fx_major_minor"), ("D1", "recent", "share_us"), ("H4", "recent", "share_us")]


def read_table(path) -> pd.DataFrame:
    return pd.read_csv(path, comment="#")


def pooled_mean(df, n_col, m_col) -> float:
    d = df[[n_col, m_col]].dropna()
    d = d[d[n_col] > 0]
    return float((d[n_col] * d[m_col]).sum() / d[n_col].sum()) if len(d) else float("nan")


def cell_summary(df, n_a, m_a, n_b, m_b, pass_col, surv_col) -> dict:
    """Counts and event-weighted pooled mean R (net of costs) of all definitions of one cell."""
    return {"tested": int(len(df)), "passed_A": int(df[pass_col].sum()) if pass_col else None,
            "survivors": int(df[surv_col].sum()) if surv_col else None,
            "pooled_mean_r_A": pooled_mean(df, n_a, m_a), "pooled_mean_r_B": pooled_mean(df, n_b, m_b),
            "events_A": int(df[n_a].fillna(0).sum()), "events_B": int(df[n_b].fillna(0).sum())}


def compare(pub, new, cell_cols, key_cols, n_a, m_a, n_b, m_b, pass_col, surv_col, stat_cols, pub_run, new_run, stage,
            cells=CELLS_BB):
    """(summary, changes): one summary row per cell (published vs rerun) and one row per definition whose pass or survivor
    status differs between the runs (or that exists in only one of them) with both sets of statistics."""
    summ, chg = [], []
    for cell in cells:
        sel = lambda d: d[(d[cell_cols[0]] == cell[0]) & (d[cell_cols[1]] == cell[1]) & (d[cell_cols[2]] == cell[2])]   # noqa: E731
        p, n = sel(pub), sel(new)
        sp = cell_summary(p, n_a, m_a, n_b, m_b, pass_col, surv_col)
        sn = cell_summary(n, n_a, m_a, n_b, m_b, pass_col, surv_col)
        row = {"stage": stage, "tf": cell[0], "track": cell[1], "group": cell[2], "published_run": pub_run, "rerun": new_run}
        for k in sp:
            row["published_" + k] = sp[k]
            row["rerun_" + k] = sn[k]
        summ.append(row)
        m = p.merge(n, on=key_cols, how="outer", suffixes=("_pub", "_new"), indicator="merge_side")
        for r in m.itertuples(index=False):
            d = r._asdict()
            pa, na = d.get(pass_col + "_pub") if pass_col else None, d.get(pass_col + "_new") if pass_col else None
            ps, ns = d.get(surv_col + "_pub") if surv_col else None, d.get(surv_col + "_new") if surv_col else None
            side = str(d["merge_side"])
            norm = lambda x: bool(x) if x is not None and x == x else False      # noqa: E731
            changed = side != "both" or norm(pa) != norm(na) or norm(ps) != norm(ns)
            if not changed:
                continue
            o = {"stage": stage, "tf": cell[0], "track": cell[1], "group": cell[2], "published_run": pub_run, "rerun": new_run,
                 "presence": {"both": "both", "left_only": "published only", "right_only": "rerun only"}[side]}
            for k in key_cols:
                o[k] = d[k]
            for k in ([pass_col] if pass_col else []) + ([surv_col] if surv_col else []):
                o["published_" + k], o["rerun_" + k] = d.get(k + "_pub"), d.get(k + "_new")
            for k in stat_cols:
                o["published_" + k], o["rerun_" + k] = d.get(k + "_pub"), d.get(k + "_new")
            chg.append(o)
    return pd.DataFrame(summ), pd.DataFrame(chg)


# ------------------------------------------------------------------------------------------
# small helpers shared by the three comparison scripts
# ------------------------------------------------------------------------------------------
import gzip  # noqa: E402
import re  # noqa: E402


def run_of(path):
    """Run ID of a table, from its footer line ("# run P3-NNNN | data ... | cost model cm-mt5-0.1 | date")."""
    with open(path, "rb") as f:
        gz = f.read(2) == b"\x1f\x8b"
    with (gzip.open(path, "rt", encoding="utf-8") if gz else open(path, "rt", encoding="utf-8")) as f:
        m = re.match(r"# run (P3-\d+) ", f.readline())
    return m.group(1)


def footer_line(path):
    with open(path, "rb") as f:
        gz = f.read(2) == b"\x1f\x8b"
    with (gzip.open(path, "rt", encoding="utf-8") if gz else open(path, "rt", encoding="utf-8")) as f:
        return f.readline().strip()


def fmt(x, nd=4):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n/a"
    if isinstance(x, (bool, np.bool_)):
        return "yes" if x else "no"
    if isinstance(x, (int, np.integer)):
        return "%d" % x
    if isinstance(x, float):
        return ("%d" % x) if x == int(x) and abs(x) >= 1 else ("%.*f" % (nd, x))
    return str(x)


def md_table(df, cols=None, nd=4) -> str:
    cols = list(cols or df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df[cols].itertuples(index=False):
        out.append("| " + " | ".join(fmt(v, nd) for v in r) + " |")
    return "\n".join(out)


def write_csv_with_footer(df, path, foot):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(foot.rstrip("\n") + "\n")
        df.to_csv(f, index=False, lineterminator="\n", float_format="%.6g")
