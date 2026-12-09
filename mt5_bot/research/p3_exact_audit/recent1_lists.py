# -*- coding: utf-8 -*-
"""RECENT-1 (`library/exact/RECENT1.md`, owner O-240 / O-241): the candidate lists, one per bar size.

For each bar size (H4, H1, M15) the units of make_level (level alone, group A, settings grid) are made for both history
tracks (long, recent), both sides (long = buys only, short = sells only) and both exit sets (base, struct), and merged
into ONE list, units unchanged, in the order track long, recent; side long, short; frames base, struct.

Difference to the make_level command line (written in the frozen text): a chart is listed when its bar size is
affordable and (M15) its bars file exists, WITHOUT the rule that it needs a qualifying year before 2019 (that rule
reads zone-1 candles to decide; RECENT-1 judges 2019-12 to 2025-11 only, and the owner asked for all markets in the
data). Charts that have no candle in the window give an error row in the run, nothing else.

Usage: python -m research.p3_exact_audit.recent1_lists --out DIR [--tf H4 --tf H1 --tf M15]"""
import argparse
import hashlib
import json
from pathlib import Path

from research.p3_exact import make_level as ML

IDS = {"H4": "RC01-A-H4", "H1": "RC02-A-H1", "M15": "RC03-A-M15"}
ORDER = [(tr, sd, fr) for tr in ("long", "recent") for sd in ("long", "short") for fr in ("base", "struct")]


def build(tf: str, out_dir: Path, has_history=None) -> dict:
    """Writes units_<ID>.json and settings_<ID>.csv; returns counts and SHA-256 values."""
    aid = IDS[tf]
    hh = has_history if has_history is not None else (lambda s, t: True)
    units, parts, seen, side_rows, charts = [], [], set(), [], set()
    side_header = None
    for tr, sd, fr in ORDER:
        res = ML.make_level("alone", "A", aid, only_tf=tf, only_track=tr, sides=sd, frames=fr, settings="grid", has_history=hh)
        d = json.loads(res["json_text"])
        for u in d["units"]:
            if u["unit_id"] in seen:
                raise SystemExit("unit id twice: %s" % u["unit_id"])
            if u["tf"] != tf:
                raise SystemExit("unit of another bar size: %s" % u["unit_id"])
            seen.add(u["unit_id"])
            charts.add(u["instrument"])
        units += d["units"]
        parts.append({"track": tr, "sides": sd, "frames": fr, "n_units": len(d["units"]), "list_id": d["list_id"],
                      "json_sha256": hashlib.sha256(res["json_text"].encode("utf-8")).hexdigest(),
                      "not_listed_no_history": d.get("not_listed_no_history", [])})
        lines = res["settings_csv"].splitlines()
        if side_header is None:
            side_header = lines[0]
        elif lines[0] != side_header:
            raise SystemExit("side tables of different columns")
        side_rows += [x for x in lines[1:] if not x.startswith(",")]             # dropped variants (empty unit_id) are listed once in the companion texts, not here
    header = {"schema": json.loads(res["json_text"])["schema"], "list_id": "recent1_alone_groupA_%s_grid_%s" % (tf, aid), "addendum": aid, "level": "alone", "group": "A", "bar_size": tf,
              "settings": "grid", "sides": "long and short (separate units)", "frames": "base and struct", "history_track": "long and recent",
              "recent1": {"parts": parts, "history_rule": "every affordable chart (no zone-1 history rule)"}, "n_units": len(units), "units": units}
    text = json.dumps(header, sort_keys=True, indent=1, ensure_ascii=True, allow_nan=False) + "\n"
    out_dir.mkdir(parents=True, exist_ok=True)
    pj = out_dir / ("units_%s.json" % aid)
    pj.write_text(text, encoding="utf-8")
    ps = out_dir / ("settings_%s.csv" % aid)
    ps.write_text("\n".join([side_header] + side_rows) + "\n", encoding="utf-8")
    if len(side_rows) != len(units):
        raise SystemExit("side table holds %d rows for %d units" % (len(side_rows), len(units)))
    return {"id": aid, "tf": tf, "n_units": len(units), "charts": len(charts), "list": str(pj), "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "side": str(ps), "side_sha256": hashlib.sha256(ps.read_bytes()).hexdigest(), "parts": [(p["track"], p["sides"], p["frames"], p["n_units"]) for p in parts]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--tf", action="append", choices=list(IDS))
    a = ap.parse_args()
    for tf in a.tf or list(IDS):
        print(json.dumps(build(tf, Path(a.out))), flush=True)


if __name__ == "__main__":
    main()
