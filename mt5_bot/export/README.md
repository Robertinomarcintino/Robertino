# MT5 export (Phase 1) - technical notes

**The owner works on a Mac, so the path in use is the MQL5 script (section A).** The Python variant
(section B) needs Windows and is kept only as a fallback.

## A. MQL5 script variant (in use)

| File | Role |
|---|---|
| `Mt5BotExport.mq5` | script run inside the terminal; read-only; writes under `Common\Files\mt5bot_export` (or `..._quicktest`) |
| `barsbin.py` | reader for `.bars` / `.bars.gz` (`load_bars_bin`), plus a reference writer that mirrors the MQL5 logic (tests only) |
| `mac/1_install_script_into_mt5.command` | copies the script into every `MQL5/Scripts` folder found on the Mac |
| `m1files.py` | loader and validator for the M1 short list files (whole or in parts), see below |
| `mac/5_collect_m1_for_upload.command` | stages the M1 short list from `mt5bot_export_m1` (see the M1 section below) |
| `mac/2_collect_for_upload.command` | copies small files and gzips bulk bars into the `robertino-mt5-data` clone; writes `manifest_sha256.tsv`; never copies `3_keep_local` or `4_SEALED_do_not_send` (`--also-local M5\|M1` adds that timeframe on request) |

Natively exported timeframes (v1.1.0): core H1, D1 (uploaded), M15, M5 (stay local, staged with `--also-local`), M1 statistics only unless `InpWriteM1`; bulk H1, D1. M30 and H4 are resampled later. Bulk tier = symbol path contains share/stock/equit/etf.
Text outputs are `.tsv` (UTF-8, LF). Appended files (`inventory_bars.tsv`, `spread_by_hour_ticks.tsv`,
`ticks_by_day.tsv`, `spread_by_year_hour_m1.tsv`, `tick_depth.tsv`) can hold repeated keys after an interrupted run:
**readers keep the last row per key.**

`.bars` format: sequence of blocks, one per calendar year written. Little-endian.
`int32 magic 0x3142354D ("M5B1")`, `int32 encoding`, `int32 n`, `int32 digits`, `double point`, `int64 time[n]`,
four price columns, `int64 tick_volume[n]`, `int32 spread[n]`, `int64 real_volume[n]`.
Encoding 1: integer points with deltas (`time` first absolute then differences; `open` first absolute then
`open - previous close`; `high`, `low`, `close` minus `open`), all `int32`. Encoding 2: absolute `int64` time and raw
`double` prices; used for a whole block when any price fails the lossless check or any delta leaves int32.

History loading follows the documented `CheckLoadHistory` pattern with bounds: 30 s for the server first date,
`InpLoadBudgetSec` (900) per unit, `InpLoadStallSec` (60) without progress. The inventory records `load_code`,
`load_seconds`, `server_first_date_m1` per unit, so a shortfall is visible.

Status (open issues I-001, I-007): never compiled, never run in a terminal. Checked against the official
documentation (identifier list in `tests/mql5_doc_identifiers.txt`) and by static tests on its text. What the quick
test must show: compiles with 0 errors; `inventory_bars.tsv` has `done` rows with plausible `first_time_text` and
`load_code` loaded/already_enough; `.bars.gz` files decode with `load_bars_bin` (it validates magic, sizes,
increasing time, high/low consistency); `last_presealed_time_text` is the last bar before 2025-12-01;
`spread_by_hour_ticks.tsv` and `sessions.tsv` are filled; `load_seconds` small enough to project the full run.

### M1 short list (v1.2.0)

One-minute bars (time, OHLC, tick volume, per-bar spread, real volume; same `.bars` format and the same sealed split)
for a short list of 15 symbols: Cocoa, Coffee, Cotton, Sugar, LDSugar, XAUUSD, XAGUSD, SpotCrude, SpotBrent, NatGas,
US30, US500, NAS100, GER40, UK100 (about 32.0 million pre-sealed bars, from the inventory).

| Item | What |
|---|---|
| Mode | `Mode = M1_SHORTLIST` (third value of `ENUM_EXPORT_MODE`); no other input needs to change |
| What it does | only the core-bars stage, only timeframe M1, M1 files written, only the short list (constant `M1_SHORTLIST_DEFAULT`); specs, costs, tick depth, bulk are skipped; H1 is loaded first as the history anchor (like in the full run) but not exported |
| `InpOnlySymbols` | new input, comma-separated exact names (spaces trimmed, case-sensitive). Empty = all, or the short list in M1 mode. In the other modes it restricts the bar, cost and tick-depth stages; specs still cover every symbol. Names that are not eligible are logged as warnings |
| Output root | `Common\Files\mt5bot_export_m1` (own `1_send_now_small`, `3_keep_local`, `4_SEALED_do_not_send`, `state`). Every path of the script is built from `g_root`, so the inventory (resume), `state/config.tsv`, deletes and file moves never touch `mt5bot_export`. Pre-sealed M1 bars: `3_keep_local\bars\M1`; from 2025-12-01 on: `4_SEALED_do_not_send\bars\M1` (never collected) |
| End of run | the alert and `summary.txt` say: `M1 RESULT: n of m symbols have M1 files ... This run wrote k files with b bars before the sealed date ... Folder: ...` and list symbols not done |
| `mac/5_collect_m1_for_upload.command` | reads only `1_send_now_small` and `3_keep_local/bars/M1` of `mt5bot_export_m1` (refuses a path inside the sealed folder), gzips into `<repo>/mt5bot_export_m1/local/bars/M1/NAME.bars.gz`, copies the small files to `small/`, writes/extends `manifest_sha256.tsv` (`path, bytes, sha256` of the raw file, `staged` = staged files, `;`-separated). A file that would be over 80 MB compressed is cut between year blocks into `NAME.part01.bars.gz`, `NAME.part02.bars.gz`, ...; a part over 95 MB is refused. Not expected: the estimate is 4 to 30 MB per symbol |
| `m1files.py` | reader: `load_m1(root, name)` joins the parts, validates (magic, sizes, strictly increasing time, high/low, whole minutes, no bar at or after 2025-12-01, no negative spread or volume); `verify_manifest(root)` compares the unpacked staged bytes with the hashes of the raw files; `list_m1_symbols`, `find_m1_parts`. Not wired into `research/common/dataloader.py` |

Owner steps (the short version for the Mac, one action per line):

1. GitHub Desktop: select `Robertino`, click **Fetch origin**, then **Pull origin** (it may say nothing to pull if it is already current).
2. Finder: Documents, GitHub, Robertino, mt5_bot, export, mac. Double-click `1_install_script_into_mt5.command`. Terminal prints where it copied `Mt5BotExport.mq5` and `DONE`. Press any key.
3. MetaTrader 5: Tools, MetaQuotes Language Editor. Left panel, Scripts, double-click `Mt5BotExport.mq5`. Click **Compile**. The bottom panel must end with `0 errors`. If it shows errors, copy the lines as text to me and stop. Close MetaEditor.
4. MetaTrader 5: View, Navigator; right-click **Scripts**, **Refresh**. Drag `Mt5BotExport` onto any chart.
5. In the settings window set **Mode** to `M1_SHORTLIST`. Change nothing else. Click **OK**.
6. Wait. The top-left of the chart shows the symbol being exported. Do not close the chart. Estimate (from the earlier run: reading 10 million M1 bars took about 9 seconds, the history was already in the terminal for 230 of 233 core symbols): probably 5 to 15 minutes for the 15 symbols; if MetaTrader has to download history again, up to about an hour. If it is interrupted, start it again the same way; it continues.
7. An alert window appears. Its text begins `M1 SHORT LIST finished` and contains `M1 RESULT: 15 of 15 symbols`. Copy that text for me. Close the alert.
8. Finder, same folder as in step 2: double-click `5_collect_m1_for_upload.command`. It must end with `DONE: everything is staged. Nothing sealed was read or copied.` and show `M1 symbols collected: 15`. Press any key.
9. GitHub Desktop: select `robertino-mt5-data`. In the Summary box type `M1 short list`. Click **Commit to main**. Click **Push origin** (about 200 to 300 MB, a few minutes).
10. Send me, as text: the alert text from step 7 and the `Summary:` block from the Terminal window in step 8 (or the line starting with `PROBLEM` if there is one).

## B. Python variant (Windows only, fallback, not in use)

Read-only export from a running MetaTrader 5 terminal via the official `MetaTrader5` package.
Deps on the owner's PC: stdlib, `numpy`, `MetaTrader5`. The code never references the order-sending
or order-checking API (a test greps the sources); only `order_calc_margin/profit` are used.

## Run
`run_export.bat` (full) / `run_quick_test.bat` (`--quick --out C:\mt5_bot_data_quicktest`). Or `python export_all.py [options]`.
Exit codes: 0 ok, 1 a stage hit an unexpected exception, 2 cannot connect / bad setup,
3 stopped because `maxbars` < 5,000,000, 4 no symbols, 130 Ctrl+C.

| option | meaning |
|---|---|
| `--out DIR` | default `C:\mt5_bot_data` |
| `--stages a,b` | subset of `specs,core_bars,core_costs,bulk_bars,bulk_costs,tick_depth` (always run in that order) |
| `--terminal-path P` | terminal64.exe for `initialize(path=)` |
| `--symbols A,B` | restrict bar/cost/tick_depth stages (specs always cover everything) |
| `--quick` | bars/costs for first 3 core + first 2 bulk symbols (sorted by group,name), 2 tick days |
| `--tick-days-core 40`, `--tick-days-bulk 10` | calendar days of ticks |
| `--sealed-from 2025-12-01` | cut, 00:00:00 on the raw server-time axis (epoch of the naive datetime as UTC). Changing it for an existing `--out` with bar state is refused. |
| `--ignore-maxbars`, `--no-zip` | |
| `--end-wait S` | (extra) seconds between end-of-history retries, default 3 |

## Stages
1. `specs`: account.json / terminal.json (whitelisted keys only), server_time.json, symbols_static.csv/.json,
   sealed specs_snapshot.csv + calc_checks.csv, deals_costs.csv, copies sessions.csv / margin_rates.csv
   (written by `ExportSessions.mq5` into Common\Files), maxbars check. Re-run every time (cheap; calc checks resume).
2. `core_bars`, 4. `bulk_bars`: paged `copy_rates_from`, then "second look". 3. `core_costs`, 5. `bulk_costs`: tick spreads. 6. `tick_depth`.
Custom symbols and `trade_mode == 0` symbols get specs only (no bars, costs, tick depth).
Every stage end: derived CSVs rebuilt from `state/`, summary.txt, manifest.csv (excludes itself, export_log.txt, zips), small-files zip.

## Bar file (`barfile.py`)
`.npz`: `time` i8 raw epoch; `open/high/low/close` = `rint(price/point)` int32 (int64 if needed) when the
round trip verifies, else raw float64 (`meta.encoding`); `tick_volume` i8, `spread` i4, `real_volume` i8; `meta` = 0-d
string with JSON (symbol, timeframe, point, digits, encoding, n, segment, sealed_from, export_time, script_version).
`barfile.load_bars(path)` -> dict of arrays (prices float64 = `np.round(ints*point, digits)`) + `meta`.
Folders: pre-cut core M15..D1 and bulk H1/D1 -> `2_send_bulk`; pre-cut core M1/M5 -> `3_keep_local`; time >= cut -> `4_SEALED_do_not_send`.
File name = symbol with chars outside `[A-Za-z0-9._-]` -> `_` plus `~sha1[:8]` if changed (also forced on trailing dot, Windows device names, case-insensitive clashes).

## Conventions / definitions
- ISO texts are the raw epoch printed as UTC (still broker server time).
- Tick spread quantiles (p25/median/...) are the "lower" quantile: sorted value at index `floor(pct*(n-1)/100)`.
- `mean_timeweighted`: each valid tick's spread weighted by seconds to the next valid tick of the same requested day (cap 60 s, last tick of a day weight 0).
  Ticks are bucketed by their own raw `time` (weekday 0=Mon, hour). Only ticks with `time_msc` inside the requested day are used (no double count at midnight).
- Tick "days" are UTC calendar days counted back from the PC's current UTC date (today included, partial); weekend days appear in `ticks_by_day.csv` with 0 ticks.
- Inventory `bars_per_year` and `largest_gap_s` use pre-cut bars only. Sealed data appear only as a count.
- Deals: only rows with a symbol are kept (deposits/balance operations dropped); `price` blank from the cut on.
- Failed units (`done:false` state) are retried on rerun; finished ones never are. Ctrl+C safe (tmp file + `os.replace`).
- Page loop: pages must strictly extend history; overlapping bars dropped by time; one page after the end is retried 3x with 3 s wait.
  Only the first timeframe of a symbol pays that; later timeframes use 1 retry of 1 s (`END_RETRIES_FAST`).
  The second look is a single probe per unit (no retry).

## Unverified assumptions about the real API (no terminal in the cloud session; open issue I-001)
The quick test on the owner's PC is the first real run. What to check in its output is in brackets.
1. `copy_rates_from(sym, tf, date, n)` returns the `n` bars ending at `date` (paging goes backwards). A request
   dated two days ahead returns the newest bars; if not, the newest page falls back to `copy_rates_from_pos`.
   [inventory: `n_total`, `first_time_iso` plausible; `pages` > 1 for M1]
2. A tz-aware UTC datetime built from a raw epoch is taken as that same value on the server-time axis.
   [inventory `last_presealed_time_iso` must be the last bar before 2025-12-01 00:00]
3. Failed or empty requests return `None` or an empty array.
4. Requesting rates starts the terminal's history download; 12 x 1.5 s is enough for the first page. End of history =
   no older bars after 3 x 3 s (first timeframe of a symbol) or 1 x 1 s (later timeframes), then one "second look"
   per unit at the end of the stage. [inventory: first bar of M1 vs D1 per symbol; `extended_on_second_look`]
5. `terminal_info().maxbars` is "Max bars in chart"; Unlimited reads as a very large number. [terminal.json]
6. `symbols_get()` returns every server symbol with `path` using backslashes. [tier counts in the log]
7. `copy_ticks_range` for one day returns all ticks of that day, sorted, without a cap. [ticks_by_day.csv]
8. `copy_ticks_from(sym, 2005-01-01, 1, ALL)` returns the earliest available tick. [tick_depth.csv]
9. `history_deals_get` items carry time, symbol, type, entry, volume, commission, fee, swap, price. [deals_costs.csv]
10. `ExportSessions.mq5` was never compiled here. Session and margin queries are assumed to work for symbols
    outside Market Watch. [sessions.csv row count per symbol]
11. Memory: about 800 MB peak for 5 million M1 bars.
12. The `.bat` files were not run on Windows.

Lead review changes (v1.0.1): fast end-of-history for later timeframes, position-based fallback for the newest
page, quick test writes to `C:\mt5_bot_data_quicktest`, only one small zip kept, `#property strict` removed.
