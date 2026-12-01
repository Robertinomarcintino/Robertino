# run_log.md

Append-only. One entry per run or decision. Result numbers appear only with a run ID and data hash.

## 2026-12-01 — P0-0001 — Phase 0 start (no data hash: archives not yet readable)

- Located Drive folder `stooq_raw` (id `11YZVbg9v1fGAQvM9uctS9zaCHt5AFW_I`). Six zips, sizes as reported by Drive:
  data-3.zip 194,120,773; data-4.zip 281,858,658; data-5.zip 548,266,840; h_us_txt.zip 654,698,041;
  data-6.zip 635,005,377; data.zip 789,169,622 bytes. All visibility PRIVATE.
- Download blocked (OI-01): Drive connector is inline-only; direct download returns the sign-in page.
  Created cloud environment "robertino" allowing `drive.google.com` and `drive.usercontent.google.com`.
- Wrote `scripts/fetch_archives.py` and `scripts/build_inventory.py`. The inventory script was
  smoke-tested on a 4-file format-only fixture (parser paths: ok / synthetic / bond-path / empty);
  that fixture is not market data and is not in the repo or the cache.
- Saved the reference strategy as `reference/cz_v3_4.pine`.
- Wrote DRAFT `PREREG.md`, `cost_model.yaml` (cm-0.1), `open_issues.md`.
- Not done: `inventory.parquet`, quality counts, [INV] fields. No backtest of any kind has been run. N = 0.
- Agents used: none spawned (orchestrator only). Approximate usage: one session, no Opus/Fable sub-calls.

## 2026-12-01 — P0-0002 — owner decisions; parallel streams started

- Owner: access "done"; use all data in the folder; parity/universe = all matching OANDA and Pepperstone instruments; project proposes added indicators; split work across cost-appropriate agents.
- GitHub push now succeeds. Drive: all six zips and the folder still report visibility PRIVATE; download re-tried for all six, all returned the sign-in page (OI-01 still blocking the inventory).
- PREREG.md → DRAFT v0.2 (decisions recorded; no threshold changed). AGENTS.md written. Roster changes with reasons: added Symbol Mapper (Haiku); forensic labelling moved to Haiku with Sonnet spot-check.
- Started in parallel (neither needs the Stooq archive): Simulator Agent (Sonnet) on the replica + TradingView parity, run P2-0001; Mutator (Sonnet) on `indicator_registry.md`.
- N = 0. No backtest on Stooq data.

## 2026-12-01 — P0-0003 — indicator registry drafted (no data, no backtest)

- Mutator (Sonnet) wrote `indicator_registry.md`: 5 modules (M1 ATR-percentile regime, M2 HTF trend alignment, M3 session filter — conditional on timestamp confirmation, M4 ADX slope, M5 anchored VWAP — conditional on real volume), 17 script-weakness hypotheses and 5 module hypotheses each with a falsification condition, 6 first combinations, and the exclusions. Written before any result exists. Not yet reviewed line-by-line by the orchestrator; it is frozen together with PREREG.md.
- N = 0.
