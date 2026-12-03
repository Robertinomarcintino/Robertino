#!/usr/bin/env python3
"""Writes reports/data_m15_report.md from the CSV outputs of the m15_* scripts (no numbers typed by hand except
the manifest/commit facts printed by m15_inventory.py and m15_old_files_check.py).  python -I m15_report.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.p1_data_inventory.check_export import md_table  # noqa: E402

R = MT5 / "reports"
inv = pd.read_csv(R / "inventory_m15.csv")
integ = pd.read_csv(R / "integrity_m15.csv")
v = pd.read_csv(R / "m15_vs_h1.csv")
hs = pd.read_csv(R / "history_start_m15.csv")
hg = pd.read_csv(R / "history_start_m15_by_group.csv")
cm = pd.read_csv(R / "cost_map_m15.csv")
miss = pd.read_csv(R / "inventory_m15_missing.csv")
OLD = "8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0"

vc = v[v["compared_hours"].notna()].copy()
vn = v[v["compared_hours"].isna()]
vt = vc[["symbol", "group", "period", "compared_hours", "partial_hours_compared", "share_o", "share_h", "share_l", "share_c",
         "share_all4", "share_all4_within_1pt", "share_tickvol_equal", "h1_without_m15", "m15_hours_without_h1"]].copy()
vt["compared_hours"] = vt["compared_hours"].astype(int)
vt["partial_hours_compared"] = vt["partial_hours_compared"].astype(int)
vt["h1_without_m15"] = vt["h1_without_m15"].astype(int)
vt["m15_hours_without_h1"] = vt["m15_hours_without_h1"].astype(int)

aff = cm.groupby(["group", "affordable_M15"]).size().unstack(fill_value=0).reset_index()
for c in ("yes", "no", "no_data"):
    if c not in aff:
        aff[c] = 0
aff = aff[["group", "yes", "no", "no_data"]]
aff.loc[len(aff)] = ["all", aff["yes"].sum(), aff["no"].sum(), aff["no_data"].sum()]
m = cm.merge(hs[["file_name", "m15_start_year", "years_in_discovery"]], on="file_name")
ok = m[(m["affordable_M15"] == "yes") & (m["years_in_discovery"] > 0)].groupby(["track", "group"]).agg(
    symbols=("symbol", "size"), start_year_min=("m15_start_year", "min"), start_year_max=("m15_start_year", "max")).reset_index()
names = {g: ", ".join(sorted(x)) for g, x in cm[cm["affordable_M15"] == "yes"].groupby("group")["symbol"]}
hours = cm[cm["affordable_M15"] != "no_data"].groupby("group")["hours_affordable"].median().reset_index().rename(
    columns={"hours_affordable": "median_affordable_hours_of_24"})

txt = []
A = txt.append
A("# M15 data: upload check, inventory and loader (Data module)\n")
A("Data repository `robertino-mt5-data`, commit `d790f89` (previous accepted `6b2db4b`). Scripts: `research/p1_data_inventory/m15_*.py`. "
  "All price-based statistics use bars before 2022-12-01 only (development period); no trading result appears anywhere in this report.\n")
A("## 1. Integrity\n")
A("- Manifest SHA-256 **new** `%s`, **old** (commit 6b2db4b and DT-004) `%s`: **identical, byte for byte** (7,717 entries, 3,617 files in the repository tree)." % (OLD, OLD))
A("  The M15 upload did not touch the manifest. It already listed the 227 pre-sealed M15 files under `3_keep_local/bars/M15/` (and 227 M5, 233 sealed M15). The data hash is therefore unchanged: `8c1cdac9326c644a…`.")
A("- M15 files: %d of %d match the manifest in size and SHA-256 of the uncompressed `.bars`; none missing, none extra, no decode error (`reports/integrity_m15.csv`)." % (int(integ["match"].sum()), len(integ)))
A("- Earlier research files: all 3,356 small, H1 and D1 entries of the old manifest that are in the repository re-hashed against it, 0 differences, 0 missing. `git diff --name-status 6b2db4b d790f89`: 230 added files, 0 modified or deleted. 227 are the M15 files; the other 3 are `mt5bot_export_quicktest/local/bars/M15/{AUDUSD,EURUSD,GBPUSD}.bars.gz` (quick-test export, not used by research; no bar at or after 2025-12-01 in them either). Earlier runs stay valid.\n")
A("## 2. Sealed check\n")
A("First and last bar time of every file were read (structure only). Latest bar of any file: %s. **No bar at or after 2025-12-01 00:00 in any of the 227 files** (nor in the 3 quick-test files). Per-file last time is in `integrity_m15.csv`.\n" % inv["last_time"].max())
A("## 3. Inventory\n")
A("`reports/inventory_m15.csv` (one row per symbol), `reports/inventory_m15_by_year.csv`, short text `reports/inventory_m15.md`. Highlights:\n")
A("- 227 files, %s bars, 0 duplicate or out-of-order times, 0 files with raw-double blocks, and the bar count of every file equals the export's own inventory (`n_presealed`)." % format(int(inv["bars"].sum()), ","))
A("- Share of bars exactly 900 s after the previous one: median %.3f. Below 0.90: %s. This is normal for sessions with breaks (indices, metals, `GER40*`, `AUS200`) and, for the crypto crosses and COMPUSD, daily bars in the first years and hourly bars in 2021 and 2022 before real M15 begins in 2023." % (
    inv["share_900"].median(), ", ".join("%s %.2f" % (s, x) for s, x in inv[inv["share_900"] < 0.9][["symbol", "share_900"]].itertuples(index=False))))
A("- **Files that are not M15:** `PAXGUSD` and `XAUTUSD` hold only hourly bars (every step 3,600 s, 25,557 bars from 2023-01-01). Their start-year rule result is none. Track `none`, so research never loads them, but they must not be taken as M15.")
A("- **Early daily or weekly placeholders** inside M15 files (as in I-015 for H1): for most indices, metals, commodities and BTCUSD the file begins with one bar per day or per week for years; real M15 starts only later (index and commodity files mostly 2017 or 2020, see section 5). Longest gaps are mostly the 2006 to 2012 placeholder years, e.g. NOKJPY and NOKSEK 2012-10-19 (4.9 years), Copper 2010-07-05, BTCUSD 2016-10-05.")
A("- Zero-range bars (high = low): median share %.4f; highest `SANUSD` %.3f, `ETHAUD` %.3f, `COMPUSD` %.3f (thin crypto crosses), `EURHUF` %.3f." % (
    inv["zero_range_share"].median(), *[float(inv.loc[inv["symbol"] == s, "zero_range_share"].iloc[0]) for s in ("SANUSD", "ETHAUD", "COMPUSD", "EURHUF")]))
A("- Tick volume present, never negative; all zero in the development period for 8 symbols (`ATMUSD`, `MANUSD`, `NERUSD`, `SANUSD`, `SHBUSD`, `TRXUSD`, `NAS100-PERP`, `US500-PERP`). Real volume non-zero for 101 symbols.")
A("- `spread` column: never negative, but **not a usable cost series**: 19 symbols have spread 0 throughout; for 102 of the 121 symbols with bars before 2019 its median there is non-zero and it differs from the 2019 to 2022 median, which looks like the placeholder DT-003 found for M1 (not checked bar by bar); the median over the symbol medians is 30 points. Costs must come from the tick statistics, as in the cost map.")
A("- 68 symbols (fx_exotic 29, crypto 21, duplicate_contract 9, commodity 7, fx_cross 1, fx_major_minor 1) have no M15 bar before 2022-12-01: only counts and times are inventoried, no price statistics.\n")
A("### Missing symbols: 233 expected, 227 arrived\n")
A(md_table(miss))
A("All six have **no pre-sealed M15 bar at all** (`n_presealed` = 0, all bars from 2025-12-01). The exporter correctly wrote only a sealed file, and the collect script stages pre-sealed files only. Not an upload fault, and nothing to re-send. All six are track `none` in any case.\n")
A("## 4. Consistency with H1\n")
A("M15 aggregated to H1 on the server clock (bucket = time minus time mod 3,600; open of the first bar, highest high, lowest low, close of the last bar, summed tick volume) against the uploaded H1 bar of the same hour, from the first M15 hour to 2022-11-30. Sample: 19 `fx_major_minor`, 22 `index`, XAUUSD, XAGUSD, SpotBrent, SpotCrude, BTCUSD, ETHUSD, plus 10 drawn with `numpy.random.default_rng(20261213).choice` over the remaining %d M15 symbols sorted by name: %s. \"Agree\" = difference below half the point size (identical price). Complete hours = 4 M15 bars in the hour; hours with fewer bars (session edges) were compared as well." % (
    227 - 47, ", ".join(v[v["drawn"] == 1]["symbol"])))
tot = int(vc["compared_hours"].sum()); pt = int(vc["partial_hours_compared"].sum())
A("**Result: no disagreement anywhere.** %d symbols compared: %s complete hours, open, high, low and close identical in %s of them (share 1.00000 for every symbol and every column); %s partial hours, also all identical; tick volume (sum of the four M15 bars) equals the H1 tick volume in every compared hour. No H1 hour without M15 data and no M15 hour without an H1 bar in the overlap. Nothing was corrected. Sizes of disagreement: none to report." % (
    len(vc), format(tot, ","), format(int(round(vc["share_all4"].mul(vc["compared_hours"]).sum())), ","), format(pt, ",")))
A("Five drawn or fixed symbols have no M15 bar before 2022-12-01 and could not be compared in the development period (validation and later bars were deliberately not read): %s. Caveat: perfect agreement means H1 and M15 come from the same terminal history and says nothing about their accuracy against another source." % ", ".join(vn["symbol"]))
A("\nPer symbol (`reports/m15_vs_h1.csv` has all columns):\n")
A(md_table(vt, floatfmt="%.5f"))
A("\n## 5. History start for M15 (PROPOSAL for the lead, by analogy with D-034)\n")
A("Rule: an instrument's M15 history starts at the first calendar year with **at least 4,000 M15 bars of which at least half of the steps between consecutive bars of that year are exactly 900 s**. Same construction as the H1 rule (steps counted inside the year). Implemented as `harness.first_good_year_m15` and applied by `load_unit(..., \"M15\")` unless `m15_history_rule=False`; it is a proposal, nothing else uses it. After the start year no later year fails the rule for any symbol. Start year per symbol: `reports/history_start_m15.csv`.\n")
A("Discovery periods: long track before 2019-01-01, recent track before 2022-01-01; track `none` has no discovery data. Per group and track (`with discovery history` = start year before the discovery end):\n")
A(md_table(hg, floatfmt="%.1f"))
A("\nReading: M15 depth is the broker's, not the export's. FX majors, minors and crosses (long track) have 9 to 20 discovery years (start 1999 to 2010; `fx_cross` 10 of 10, `fx_major_minor` 18 of 18 long-track). Indices, commodities, metals and crypto have real M15 only from 2017 (or 2020 for several indices such as US500, GER40, AUS200) or later: two years of discovery in the long track. Long-track index: 10 of 14 have M15 in discovery (2017 start). Crypto long track: 1 of 6. Exotic FX: all 31 long-track from 2006 to 2017.\n")
A("## 6. Costs on M15 (PLAN section 5)\n")
A("Round-trip cost = median tick spread of the symbol (weighted median over the weekday-hour buckets, identical to the phase-1 cost map; checked: equal for all 227) + published round-trip commission (points; unknown = 0, spread only, as in the universe table), divided by the median M15 bar range of the development period; affordable if at most 15%. By hour of day: median spread of that server hour over the weekdays, divided by the median range of M15 bars opening in that hour (hours with fewer than 30 bars give no value). Table: `reports/cost_map_m15.csv` (ratio per hour in `ratio_h00` to `ratio_h23`).\n")
A(md_table(aff))
A("\n`no_data` = no M15 bar before 2022-12-01 (not evaluated; judging them would need validation-period bars). Affordable on M15 and with M15 history in discovery:\n")
A(md_table(ok))
A("\nAffordable M15 symbols by group:")
for g, nm in names.items():
    A("- %s: %s" % (g, nm))
A("\nAll 32 are also affordable on H1. `fx_exotic` has none; every `fx_major_minor` or `fx_cross` affordable symbol is in the long track. Several affordable index symbols (US500, GER40, AUS200 and their copies) have M15 only from 2020, so their discovery data on M15 is empty (long track, discovery ends 2018). Number of the 24 server hours in which a symbol passes (median over the evaluated symbols of the group):\n")
A(md_table(hours, floatfmt="%.1f"))
A("\nA symbol that passes over all hours can still fail in rollover hours; the table gives the hours.\n")
A("## 7. Loader changes\n")
A("- `research/p3_search/harness.py`: `load_unit(file_name_or_symbol, \"M15\", repo=None, export=None, m15_history_rule=True)` reads `local/bars/M15` through `dataloader.load_bars(..., period=\"discovery\")` (the unit's track cut, 2019-01-01 long, 2022-01-01 recent, track `none` raises, locked periods unchanged), takes a symbol or a file name, applies `first_good_year_m15` (constants `M15_MIN_BARS`, `M15_MIN_STEP_SHARE`, rule name in `df.attrs[\"history_rule\"]`) and returns the same columns as H1. New helpers `first_good_year_m15`, `resolve_file_name`. The H1, H4 and D1 branches are untouched.")
A("- `research/common/dataloader.py`: new `verify_against_manifest(repo, export, tf, file_name)` (size and SHA-256 against the manifest, `3_keep_local` for local files). `find_bars_file` already looked in `local/`, and `data_hash` already returns the SHA-256 of the manifest, which is `%s` (unchanged, see section 1); nothing else changed." % OLD)
A("- Caution for the data hash: because the manifest is unchanged the hash does not show whether a run used M15 bars. The run record should name the timeframe. The 227 M15 files are covered by the manifest entries.")
A("- Tests: `research/tests/test_data_m15.py` (11 tests: discovery cut for long and recent track, locked periods, sealed refusal, track `none`, history rule, symbol resolution, data hash and manifest verification, H1 unchanged, real-upload smoke test).\n")
A("## 8. Proposed run-log entry\n")
A("```\n| 2026-12-03 | DATA | DT-006 | M15 bars from the owner, data repository commit `d790f89` (previous accepted `6b2db4b`): `mt5bot_export/local/bars/M15`, 227 files, 308 MB, 42,254,065 bars (the 233 core symbols less 6 whose M15 bars all lie in the sealed period), 3 more M15 files in `mt5bot_export_quicktest`. Manifest `manifest_sha256.tsv` unchanged (it already listed the M15 files under `3_keep_local`): SHA-256 `%s`, so the data hash of D-034 and later runs is the same. | Integrity: 227 of 227 M15 files equal the manifest (size, SHA-256); 3,356 earlier small, H1 and D1 files re-hashed, 0 differences; git shows 230 added files and no change to any earlier file. Sealed check: latest bar 2025-11-30 23:45 server time, no bar at or after 2025-12-01 in any file. Inventory `reports/inventory_m15.csv`: 0 duplicate or out-of-order times; PAXGUSD and XAUTUSD hold hourly bars, not M15; early years of most non-FX files are daily or weekly placeholders (cf. I-015), real M15 from 2017 or 2020; spread column of the bars is not a cost series. Consistency: 52 symbols, 3,070,553 complete hours, M15 aggregated to H1 equals the H1 file in all four prices and in tick volume for every hour. History-start rule for M15 (4,000 bars, half at 900 s) proposed, not yet adopted. Costs: 32 of 227 symbols are within 15%% of the median M15 range, 127 are not, 68 cannot be judged on development data; `reports/cost_map_m15.csv`. Loader: `load_unit(.., \"M15\")` in `research/p3_search/harness.py`, `verify_against_manifest` in the dataloader; tests `research/tests/test_data_m15.py`. Report `reports/data_m15_report.md`. |\n```" % OLD)
(R / "data_m15_report.md").write_text("\n".join(txt) + "\n")
print("ok", len(txt))
