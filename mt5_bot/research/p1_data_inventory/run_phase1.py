#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run phase 1 for one export: acceptance (2) -> inventory (3) -> cost map (4), then findings.md.

    python run_phase1.py --repo /home/user/robertino-mt5-data --export mt5bot_export_quicktest [--force]
"""
import argparse
import datetime as _dt
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

import pandas as pd  # noqa: E402

from research.common import dataloader as dl  # noqa: E402
from research.p1_data_inventory import build_cost_map, build_inventory, check_export  # noqa: E402
from research.p1_data_inventory.check_export import md_table  # noqa: E402


def write_findings(study, repo, export_name, acc, inv_run, inv_res, cm_run, cm_res, acc_checks, note=None):
    inv = inv_res["inv"] if inv_res else None
    cm = cm_res["cm"] if cm_res else None
    L = ["# Phase 1 findings (generated digest)", "",
         "Generated %s by `run_phase1.py`. Every number below comes from the runs listed; nothing is estimated." %
         _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "",
         "| item | value |", "|---|---|",
         "| export | %s |" % export_name, "| data hash (sha256 of manifest_sha256.tsv) | %s |" % acc.get("data_hash"),
         "| date range of the data | %s |" % acc.get("date_range"), "| cost model | %s |" % dl.COST_MODEL,
         "| acceptance run | %s (%s) |" % (acc["run_id"], acc["overall"]),
         "| inventory run | %s |" % (inv_run.run_id if inv_run else "not run"),
         "| cost map run | %s |" % (cm_run.run_id if cm_run else "not run"), ""]
    if note:
        L += ["> " + note, ""]
    c = acc["counts"]
    L += ["## 1. Acceptance", "", "%d PASS, %d WARN, %d FAIL, %d INFO. Full report: `acceptance_report.md`." % (
        c["PASS"], c["WARN"], c["FAIL"], c["INFO"]), ""]
    bad = [r for r in acc["checks"] if r["status"] in ("FAIL", "WARN")]
    if bad:
        L += [md_table(pd.DataFrame([{"status": r["status"], "section": r["section"], "check": r["check"],
                                      "detail": r["detail"]} for r in bad])), ""]
    if inv is not None:
        L += ["## 2. Key counts", "", md_table(inv.groupby(["tier", "tf", "status"]).size().reset_index(name="units")), "",
              "Symbols in symbols_static.tsv: %d." % inv_res["n_symbols"], "",
              "## 3. Short-history decision (PLAN section 4, core instruments only)", ""]
        if export_name.endswith("quicktest"):
            L += ["**Quick test: the decision rests on the few core instruments the quick test exported. It is "
                  "indicative only and must be taken from the full export.** M1 and M5 rows come from the "
                  "inventory only (files stay on the owner's PC).", ""]
        L += [md_table(pd.DataFrame(inv_res["decisions"]), "%.3f"), "",
              "The decision for M15 and H1 applies to the resampled M30 and H4. It is settled by this inventory "
              "and must be logged in run_log.md before phase 3.", ""]
    if cm is not None:
        L += ["## 4. Affordability (cost ratio > 0.15 => not affordable)", ""]
        if cm_res["spread_only"]:
            L += ["**Spread only: commission not yet measured (open issue I-002). Affordable counts are an upper bound.**", ""]
        L += [md_table(cm_res["counts"]), ""]
    issues = list(inv_res["issues"]) if inv_res else []
    if cm_res:
        issues += cm_res["issues"]
    if cm_res and cm_res["spread_only"]:
        issues.append("I-002 commission not measured: cost ratios are spread only (commission.csv optional input)")
    issues += ["acceptance %s: %s - %s" % (r["status"], r["check"], r["detail"]) for r in acc["checks"]
               if r["status"] == "FAIL"]
    L += ["## 5. Open issues", ""] + (["- " + i for i in issues] if issues else ["- none"]) + [""]
    L += ["---", "run %s / %s / %s | data %s | %s | cost model %s" % (
        acc["run_id"], inv_run.run_id if inv_run else "-", cm_run.run_id if cm_run else "-",
        (acc.get("data_hash") or "no-manifest")[:16], acc.get("date_range"), dl.COST_MODEL), ""]
    (Path(study) / "findings.md").write_text("\n".join(L), encoding="utf-8")


def outcome_paragraph(acc, inv_res, cm_res, stopped):
    if stopped:
        n = acc["counts"]["FAIL"]
        return ("Phase 1 stopped after the acceptance check of %s: %d FAIL (run %s). Inventory and cost map were "
                "not built; fix the export or re-run with --force." % (acc["export"], n, acc["run_id"]))
    dec = ", ".join("%s: %s" % (d["tf"], "short-history rule applies" if d["short_history_rule"] else "36/12 split")
                    for d in inv_res["decisions"] if d["tf"] in ("M15", "H1", "D1"))
    cm = cm_res["cm"]
    parts = []
    for tf, g in cm.groupby("tf"):
        ok = int((g["not_affordable"] == "no").sum())
        parts.append("%s %d/%d affordable" % (tf, ok, len(g)))
    return ("Phase 1 of %s: acceptance %s (%d PASS, %d WARN, %d FAIL; run %s). Short-history decision: %s. "
            "Affordability (%s): %s. Data hash %s." % (
                acc["export"], acc["overall"], acc["counts"]["PASS"], acc["counts"]["WARN"], acc["counts"]["FAIL"],
                acc["run_id"], dec or "n/a", "spread only" if cm_res["spread_only"] else "spread + commission",
                "; ".join(parts), (acc.get("data_hash") or "n/a")[:16]))


def run_phase1(repo, export_name, runs_root=None, study_dir=None, force=False, workers=1, commission_path=None):
    study = Path(study_dir) if study_dir else HERE
    study.mkdir(parents=True, exist_ok=True)
    run, C, overall = check_export.run_acceptance(repo, export_name, runs_root, workers)
    import json
    acc = json.loads((run.dir / "acceptance.json").read_text(encoding="utf-8"))
    shutil.copy2(run.dir / "acceptance_report.md", study / "acceptance_report.md")
    if overall == "FAIL" and not force:
        write_findings(study, repo, export_name, acc, None, None, None, None, C,
                       note="Stopped: the acceptance check has FAIL results. Inventory and cost map not built.")
        return {"stopped": True, "acceptance": acc, "paragraph": outcome_paragraph(acc, None, None, True)}
    inv_run, inv_res = build_inventory.run_inventory(repo, export_name, runs_root, study)
    cm_run, cm_res = build_cost_map.run_cost_map(repo, export_name, runs_root, study, commission_path)
    note = "Built with --force although acceptance has FAIL results." if overall == "FAIL" else None
    write_findings(study, repo, export_name, acc, inv_run, inv_res, cm_run, cm_res, C, note)
    return {"stopped": False, "acceptance": acc, "inventory_run": inv_run.run_id, "cost_map_run": cm_run.run_id,
            "paragraph": outcome_paragraph(acc, inv_res, cm_res, False), "decisions": inv_res["decisions"]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=dl.DEFAULT_REPO)
    ap.add_argument("--export", default="mt5bot_export_quicktest")
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--study-dir", default=str(HERE))
    ap.add_argument("--commission", default=str(HERE / "commission.csv"))
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    r = run_phase1(a.repo, a.export, a.runs_root, a.study_dir, a.force, a.workers, a.commission)
    print(r["paragraph"])
    return 1 if r["stopped"] else 0


if __name__ == "__main__":
    sys.exit(main())
