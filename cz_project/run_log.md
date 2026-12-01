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
