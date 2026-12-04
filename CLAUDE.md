# CZ confluence research project — standing rules

Project root: `cz_project/`. Read `cz_project/PREREG.md`, `open_issues.md` and the tail of `run_log.md` first.

## Non-negotiable
1. Every reported number comes from a logged run (run ID + data hash). Nothing estimated or remembered.
2. Never generate, interpolate or modify market data. Resampling real bars is allowed; bootstrap of real trades only for CIs, labelled.
3. Never change a rule, exclusion, gate or parameter after seeing results in order to pass. A change is a new logged variant.
4. Test and vault judge candidates, never choose among them. Once per champion, enforced by `gate.py` spent markers.
5. Every variant tested counts toward N; N is in every leaderboard.
6. Report negative results in full.
7. Missing or uncertain: log in `open_issues.md`, skip only that step, continue.

## Consumption
- Scripts do the compute; LLM calls are for code, labels, critique, decisions.
- Opus ≈ 2 calls per cycle. Fable once per final candidate (red team).
- Summaries to disk; raw logs stay out of context. `/clear` between phases.
- Stop at 80% of a usage allowance and resume in the next window.

## Phases (stop at each checkpoint for owner approval)
0 inventory + PREREG → 1 cache/quality/resampling → 2 simulator vs TradingView + leakage →
3 search cycles (review every 3) → 4 vault/test → 5 red team, Pine, final report.

## Practical
- Data cache lives outside the repo (`/home/user/stooq_cache`), re-fetched per session with `cz_project/scripts/fetch_archives.py`. Never commit data or zips.
- Run outputs: `cz_project/runs/<run_id>/`. Figure footers: run ID, data hash, date range, cost model version.
- Agent roster and models are fixed in the brief; add none without a written reason in `run_log.md`.
- `reference/cz_v3_4.pine` is the unmodified reference; never edit it.

## Owner's definitions (applies to `mt5_bot/` and every other project here)
- What the owner has defined (a rule, a number, a time, a word) is used exactly as he gave it. Never replace it, reinterpret it or "improve" it.
- Where his definition is silent or unclear, ask him before building or testing. Do not fill the gap with an assumption.
- Before building or testing a rule of his, restate it in his own words, list every value he has not given, and get his answer.
- If work must go on before he answers, every value filled in is listed as "mine, not yours" in the same message and in the log, and nothing is reported as a result of his rule until he has confirmed those values.
- A test of a different version (other timeframe, entry, stop or exit) is never reported as a test of his rule.
