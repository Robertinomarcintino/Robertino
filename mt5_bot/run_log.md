# Run log — mt5_bot

Every run, result, decision and owner instruction, in order. Newest at the bottom.
Format: `date | type | id | what | result / decision`. Types: OWNER, DECISION, RUN, DATA, ISSUE.

| Date | Type | ID | What | Result / decision |
|---|---|---|---|---|
| 2026-12-02 | OWNER | O-001 | Project brief (`mt5_project/FABLE_PROMPT.md`): build an MT5 Expert Advisor for Pepperstone Razor; research from scratch on MT5 data only; phases 0–9 with checkpoints; first actions 1–4. | Accepted. Phase 0 started. |
| 2026-12-02 | DECISION | D-001 | Project is independent of `cz_project/`. Its data, rules and results are not read or used. Its standing rules of conduct (logged runs, no invented data, no post-hoc changes, judge-not-choose, N counted, negatives reported) are adopted in `PLAN.md` §10. | — |
| 2026-12-02 | DECISION | D-002 | `PLAN.md` DRAFT v0.1 written: conventions, thresholds T1–T9, score formula, calendar split (dev → 2022-11-30, validation 2022-12-01 → 2025-11-30, sealed from 2025-12-01), cost model outline, proof tests P1–P7, budget. | Awaiting owner confirmation. Not frozen. |
| 2026-12-02 | DECISION | D-003 | Sealed period is physically withheld: export script writes bars ≥ 2025-12-01 and all price-snapshot spec fields (bid/ask/last, session prices, tick values) to `4_SEALED_do_not_send/` on the owner's PC. Spread-only statistics from recent ticks are the one stated exception. | In `PLAN.md` §4. |
| 2026-12-02 | DECISION | D-004 | Export tiers: "core" (everything except share-like groups) gets M1–D1; "bulk" (path matches share/stock/equit/etf, or a group with > 150 symbols) gets H1 and D1. M1 and M5 stay on the owner's PC until requested, to keep uploads small. Bar files store prices as integer points with a verified lossless round trip. | Implemented in `export/`. |
| 2026-12-02 | DECISION | D-005 | Export scripts written by the Data module (Sonnet) from the lead's specification, tested here against a fake `MetaTrader5` module (test fixture only, no market data), reviewed by the lead. | See `export/README.md`. |
| 2026-12-02 | DECISION | D-006 | Google Drive connector not used for data: it returns file content as text into the model's context, unusable for hundreds of MB. Small results come back as a chat attachment; bulk bars need a private GitHub data repository (owner to approve). | Asked in the phase-0 message. |
| 2026-12-02 | RUN | T-001 | Export tooling test suite against the fake terminal (`cd mt5_bot/export && python -m pytest -q`), script version mt5export 1.0.1. | 42 passed. No real-terminal run yet (I-001). Lead review changes listed in `export/README.md`. |
| 2026-12-02 | OWNER | O-002 | "Do everything you can with your description for GitHub. I'm working on Mac, not Windows." | Taken as: approval of the private GitHub data repository, and the owner's computer is a Mac. |
| 2026-12-02 | DECISION | D-007 | Private repository `Robertinomarcintino/robertino-mt5-data` created (README, ignore rules) as the data channel. Owner uploads with GitHub Desktop; the session reads it with git. Sealed and keep-local folders are ignored there and never copied by the collect script. | Supersedes the chat-attachment idea in D-006. Closes I-006. |
| 2026-12-02 | DECISION | D-008 | Export rebuilt as an MQL5 script (`export/Mt5BotExport.mq5`) because the `MetaTrader5` Python package is Windows-only. Natively exported timeframes: core M1, M5, M15, H1, D1; bulk H1, D1. M30 and H4 are resampled from real bars when needed (allowed by `PLAN.md` §4) and checked against the tester in phase 2. Bar files: binary blocks per year, integer points with deltas, lossless; gzip on upload. The Windows/Python scripts stay as an unused fallback. | Written by the MQL5 module (Sonnet) from the lead's specification, reviewed by the lead. |
| 2026-12-02 | DECISION | D-009 | Environment network allowlist extended (owner approved the prompt): `download.mql5.com`, `www.mql5.com`. Used to read the official MQL5 documentation. | Installing MetaEditor under Wine for compile checks was blocked by the session's permission layer (twice); not worked around. See I-007. |
| 2026-12-02 | RUN | T-002 | Export test suite after adding the MQL5 variant: `cd mt5_bot/export && python -m pytest -q` (bar format round trip, Mac scripts on a fake home tree, static checks of the MQL5 text against documented identifiers). Script version Mt5BotExport 1.0.1. | 83 passed. The MQL5 script itself is not compiled or run (I-001, I-007). Lead review: history-load stall no longer repeats per timeframe; stall limit 60 s. |

## Open issues

| ID | Opened | Issue | Effect | Status |
|---|---|---|---|---|
| I-001 | 2026-12-02 | Export scripts have never run against a real terminal (none available in the cloud session). Assumptions are listed in `export/README.md`. | First step for the owner is a 5-minute quick test, uploaded and checked before the long run. | open |
| I-002 | 2026-12-02 | Commission is not exposed in symbol specifications. | Measured in phase 2 from Strategy Tester deals, and from account deal history if any exists. Until then no cost figure includes commission. | open |
| I-003 | 2026-12-02 | Historical swap rates are not available from the terminal. | Current rates applied to the past; stress case × 1.5 (`PLAN.md` §5). | open |
| I-004 | 2026-12-02 | Lead model's training knowledge overlaps validation and part of the sealed period. | Mitigations in `PLAN.md` §7.3; red-team item. | open |
| I-005 | 2026-12-02 | Pepperstone terms on prohibited trading practices have not been read yet. | Must be read and summarised before phase 4 (strategy design); doubtful techniques go to the owner. | open |
| I-006 | 2026-12-02 | Channel for bulk data (hundreds of MB) not yet agreed. | — | closed 2026-12-02 by D-007 |
| I-007 | 2026-12-02 | No MQL5 compiler in the cloud session: MQL5 code is checked against the documentation and by tests on its text, but is first compiled on the owner's Mac. | A compile error costs one round trip. The owner guide tells him to stop and send the error lines. Applies to every Expert Advisor in later phases unless a compile check becomes available. | open |
