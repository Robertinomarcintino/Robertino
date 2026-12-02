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

## Open issues

| ID | Opened | Issue | Effect | Status |
|---|---|---|---|---|
| I-001 | 2026-12-02 | Export scripts have never run against a real terminal (none available in the cloud session). Real-API assumptions are listed in `export/README.md`. | First step for the owner is a 5-minute quick test before the long run. | open |
| I-002 | 2026-12-02 | Commission is not exposed in symbol specifications. | Measured in phase 2 from Strategy Tester deals, and from account deal history if any exists. Until then no cost figure includes commission. | open |
| I-003 | 2026-12-02 | Historical swap rates are not available from the terminal. | Current rates applied to the past; stress case × 1.5 (`PLAN.md` §5). | open |
| I-004 | 2026-12-02 | Lead model's training knowledge overlaps validation and part of the sealed period. | Mitigations in `PLAN.md` §7.3; red-team item. | open |
| I-005 | 2026-12-02 | Pepperstone terms on prohibited trading practices have not been read yet. | Must be read and summarised before phase 4 (strategy design); doubtful techniques go to the owner. | open |
| I-006 | 2026-12-02 | Channel for bulk data (hundreds of MB) not yet agreed. | Blocks phase 3, not phase 1 (inventory and cost map need only the small zip). | open |
