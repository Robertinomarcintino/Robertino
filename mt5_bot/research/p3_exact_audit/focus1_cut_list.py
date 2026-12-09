# -*- coding: utf-8 -*-
"""FOCUS-1 (`library/exact/FOCUS1.md`): cut a list written by make_level to the focus markets of its bar size. The units kept
are copied unchanged (same dicts, same unit ids); the header gets n_units, the list id given, the markets and the SHA-256
of the source list. The side table of the grid (settings_<ID>.csv) is cut the same way when given.

Usage: python -m research.p3_exact_audit.focus1_cut_list --src LIST.json --out-id ID --out-dir DIR [--side settings_<ID>.csv]"""
import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

FOCUS = {"H4": ["AUS200", "EUSTX50", "FRA40", "GER40", "HK50", "JPN225", "NAS100", "UK100", "US2000", "US30", "XAUAUD", "XAUEUR", "XAUUSD", "USDJPY"],
         "H1": ["AUS200", "FRA40", "GER40", "HK50", "JPN225", "NAS100", "UK100", "US2000", "US30", "XAUAUD", "XAUUSD", "USDJPY"]}


def cut(src: Path, out_id: str, out_dir: Path, side: Path = None) -> dict:
    raw = src.read_bytes()
    d = json.loads(raw.decode("utf-8"))
    tf = d.get("bar_size")
    if tf not in FOCUS:
        raise SystemExit("bar size %r is not a FOCUS-1 bar size" % tf)
    keep = set(FOCUS[tf])
    units = [u for u in d["units"] if u["instrument"] in keep]
    found = sorted({u["instrument"] for u in units})
    missing = sorted(keep - set(found))
    if any(u.get("tf", tf) != tf for u in units):
        raise SystemExit("a unit of another bar size")
    out = dict(d)
    out["units"] = units
    out["n_units"] = len(units)
    out["list_id"] = out_id
    out["focus1_cut"] = {"markets": FOCUS[tf], "source_sha256": hashlib.sha256(raw).hexdigest(), "source_list_id": d.get("list_id"),
                         "source_n_units": len(d["units"]), "markets_without_units": missing}
    text = json.dumps(out, sort_keys=True, indent=1, ensure_ascii=True, allow_nan=False) + "\n"
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / ("units_%s.json" % out_id)
    p.write_text(text, encoding="utf-8")
    res = {"list": str(p), "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "n_units": len(units), "markets": found, "markets_without_units": missing,
           "source_sha256": out["focus1_cut"]["source_sha256"], "source_n_units": len(d["units"])}
    if side is not None:
        st = pd.read_csv(side, comment="#")
        ids = {u["unit_id"] for u in units}
        sc = st[st["unit_id"].isin(ids)]
        if len(sc) != len(units):
            raise SystemExit("side table holds %d of the %d kept units" % (len(sc), len(units)))
        sp = out_dir / ("settings_%s.csv" % out_id)
        sc.to_csv(sp, index=False)
        res["side"] = str(sp)
        res["side_sha256"] = hashlib.sha256(sp.read_bytes()).hexdigest()
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out-id", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--side", default=None)
    a = ap.parse_args()
    print(json.dumps(cut(Path(a.src), a.out_id, Path(a.out_dir), Path(a.side) if a.side else None), indent=1))


if __name__ == "__main__":
    main()
