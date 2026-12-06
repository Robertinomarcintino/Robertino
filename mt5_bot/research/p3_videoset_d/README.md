# p3_videoset_d: exact Python rebuilds of the 22 held TradingView indicators (engineering base)

Scope: engineering only. Nothing here runs a strategy, a backtest or a trade simulation, produces a performance number, a run ID or a registry row. Bars are used only as input arrays for equality tests,
and only through the project's loader (`research.p3_videoset_c.pipeline.prep_checked`, via `harness.real_bars`).

Purpose: the owner requires every indicator to work in our engine exactly as it works in Pine. The proof is that the rebuild and the original, run on the same candles on the platform, give the same values
candle by candle. The lead makes the (scarce) platform calls; this package makes the comparison mechanical.

## Files

| file | role |
|---|---|
| `pine_ta.py` | numpy / numba versions of every Pine built-in used by the 22 sources; each docstring states the start-up rule and DOCUMENTED / ASSUMED |
| `pine_ref.py` | second, independent plain-Python bar-by-bar version of the same functions (same choices, different code) |
| `probe_spec.py`, `gen_probes.py` | the list of platform probes (key, Pine expression, python recomputation, candidate readings) and the generator of the Pine files |
| `probe_builtins_1.pine`, `_2`, `_3`, `_ha` | our own Pine v5 probe scripts (55 / 53 / 29 / 11 plots, limit 64). Regenerate with `python -m research.p3_videoset_d.gen_probes` after editing probe_spec.py |
| `tv_io.py` | tolerant loader for the platform JSON (rows or columns) and for bar-history JSON |
| `probe_check.py` | `python -m research.p3_videoset_d.probe_check <json>`: recompute each probe key with pine_ta, print per key bars / differences / max abs diff / first differing bar |
| `compare_tv.py` | `python -m research.p3_videoset_d.compare_tv <module> <json> [--history h.json]`: compare a rebuild with the platform output of the original, key by key |
| `instrument.py` | builds the output-only copy of a source (source text unchanged + appended plots) into the private folder |
| `harness.py` | `real_bars`, `assert_nan_equal`, `validate_meta`, `verify_source` helpers for the ports and their tests |
| `OPEN_POINTS.md` | one section per indicator for every point the source leaves open |

## Platform workflow (lead)

1. Probe once per symbol / bar size: run `probe_builtins_1.pine`, `_2`, `_3` (and `_ha` if the Heikin-Ashi reading is wanted) on a chart with at least 900 bars, ask the tool for the plots of the **last
   900 or more bars** (the scripts use `calc_bars_count = 900`, so the platform's calculation starts at the first returned bar and the start-up behaviour is visible). Save each JSON.
   `python -m research.p3_videoset_d.probe_check probe1.json` prints a table; rows `key [reading]` show which candidate rule matched (`<= best`). A mismatch on a key whose reading is ASSUMED means
   `pine_ta.py` must be corrected through a NEW logged change (change the default reading or the rule, update the docstring from ASSUMED to DOCUMENTED-BY-PROBE with the probe file and date), never silently.
2. Per indicator: run the output-only copy (below) on a chart, take the plot output of the last N bars, optionally also a deeper OHLCV history to warm up, and run
   `python -m research.p3_videoset_d.compare_tv ind_<short> out.json [--history hist.json]`. Exit code 0 = equal on every compared key; 1 = mismatch (first mismatch time and both values printed);
   2 = the history bars disagree with the platform's own bars in the overlap (data problem, not a code problem).
   Without `--history`, state-dependent indicators are only comparable if the original also started at the first window bar (e.g. `calc_bars_count`), so state which one applies in OPEN_POINTS.md.

## Contract for a port

One module per indicator, `ind_<short>.py` in this package (short names in the table below), exposing

```python
META = {
    "name": "...", "author": "...",
    "source_file": "/home/user/owner_private/indicators/videos/<file>.pine",
    "source_sha256": "<64 hex, must equal the file's hash; harness.verify_source checks it>",
    "pine_version": 4,                      # 4 / 5 / 6; a source without a version line is Pine v1: write 1 and put its semantics into OPEN_POINTS.md
    "defaults": {"len": 10, ...},           # the script's PUBLISHED defaults, same names as the keyword arguments of compute (own names, snake_case, not the source's identifiers if you can avoid it)
    "outputs": {"<key>": {"kind": "line"|"side"|"event"|"zone"|"value", "desc": "..."}, ...},
}
def compute(bars: dict, **params) -> dict[str, np.ndarray]: ...
```

* `bars` keys: `t` (unix seconds, int64), `o`, `h`, `l`, `c`, `v` (float64, `v` = tick volume as the platform's `volume` for our data). One call = one instrument, one bar size, oldest bar first.
* Every returned array has the length of `bars["t"]` and is aligned bar for bar. Bar 0 of `bars` is the script's first bar (history that does not exist is `na`). `na` = NaN. No look-ahead: value at bar i
  uses bars 0..i only, exactly as the script on a closed bar.
* kinds: `line` = a plotted level or oscillator value (float); `value` = any other number (counter, score); `side` = a LASTING state +1 / -1 / 0 (float or int, never NaN); `event` = bool (or 0/1) true on the
  bar where the original marks it (the plotted bar, i.e. `offset=0`; if the original draws a mark with a negative plot offset, document the shift in `desc` and keep the event on the confirming bar);
  `zone` = a price level (a box edge, a stop line): one key per level (`zone_top`, `zone_bottom`), NaN when no zone exists.
* Output keys must not be `t,o,h,l,c,v,bar_index,time`. Use only keys that the original can plot as one number per bar (the output-only copy has to expose them, see below). Drawing objects (labels, boxes,
  tables) are not outputs: expose the numbers behind them.
* Use `pine_ta` for every built-in (do not re-implement `ema`, `rma`, ... locally). If a source needs a built-in that `pine_ta` lacks, add it to `pine_ta.py` AND `pine_ref.py` with the start-up docstring and a probe in `probe_spec.py` (this is the lead's call: ask first). Do not change an existing `pine_ta` function without the lead.
* A source function with state (`var`, `:=`, recursion) is ported as a loop; use numba (`@nb.njit(cache=True)`) only if a plain numpy form is impossible and the loop is slow (style: `p3_videoset_c/alphatrend.py`).
* Parameters that change the algorithm's *reading* (an ambiguity) are keyword arguments with the ASSUMED reading as default, never a hard-coded choice; list them in OPEN_POINTS.md.

## Second port and test

Write `ref_<short>.py` directly from the Pine source (not from `ind_<short>.py`): plain Python loops, bar by bar the way Pine executes, using `pine_ref` for the built-ins. Same `compute(bars, **params)` signature,
same keys. Test file `research/tests/test_p3_videoset_d_<short>.py` (template):

```python
import pytest, numpy as np
from research.p3_videoset_d import harness as H, ind_xxx, ref_xxx
@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)                  # EURUSD D1, XAUUSD H4, NAS100 H1: real discovery bars through prep_checked
def test_fast_equals_reference(sym, tf):
    b = H.real_bars(sym, tf, 2500)
    f, r = ind_xxx.compute(b), ref_xxx.compute(b)
    assert set(f) >= set(ind_xxx.META["outputs"])
    for k in ind_xxx.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
def test_meta():
    assert H.validate_meta(ind_xxx.META) == []
    H.verify_source(ind_xxx.META)
```
Also test non-trivial content (the signals are not all empty on the real bars) and at least one hand-made case with NaN at the start. The ports only prove "fast == reference"; equality with the original is shown only by `compare_tv`.

## Output-only copy for the platform

`instrument.py` builds it. The result = the exact source text, nothing changed, followed by appended lines `plot(bar_index, title="bar_index")`, `time`, `o`, `h`, `l`, `c`, `v` (open/high/low/close/volume) and one `plot`
per META output (title = META key; events written as `(expr) ? 1 : 0`). The expressions are the source's own global variables, listed one per line as `key = expression` in a file `<short>.plots.txt` that
lives in the private folder (it contains the source's identifiers). Both files are stored ONLY in `/home/user/owner_private/indicators/videos/instrumented/`, never in the repository (the tool refuses any other
output folder). Notes: a plotted expression must be a global variable (not inside a function / `if`); the total plot count including the source's own plots must stay <= 64 (the tool counts by text and refuses above 64).
If the original's value is only available in a local scope, say so in OPEN_POINTS.md and ask the lead; do not edit the source part.

## Rules for third-party text

Third-party source text is never copied into the repository: own variable names, comments in own words, no pasted fragments (not even in tests or docstrings). `META["source_file"]` only points to the private
file. If the source is ambiguous without the platform, write it in OPEN_POINTS.md (own words) and implement the ASSUMED reading as a switchable default; nothing is decided silently. The two Chris Moody
scripts have no version line (Pine v1 behaviour on the platform); flag every semantics difference you know about.

## Pine semantics used by `pine_ta` (summary; docstrings are the authority)

na = NaN; a comparison with NaN is false; `x[n]` = `shift(x, n)` (NaN for the first n bars); `nz(x)` = 0 for NaN. The start-up rule of every function is in its docstring, labelled DOCUMENTED (Pine
manual, as far as the author knows it; no online lookup was possible) or ASSUMED (to be settled by `probe_check`). The table `pine_ta.STARTUP` lists them. Key facts every port should keep in mind:
`ta.ema` is seeded with the first source value (value on bar 0); `ta.rma` / `ta.atr` seed with an SMA (first value on bar n-1); `ta.rsi` first value on bar n; `ta.tr` is NaN on bar 0 while `ta.atr` uses
`tr(true)` (h-l on bar 0), so `sma(ta.tr, n)` starts one bar later than `atr`; `ta.highest(len)` without source is `highest(high, len)`; pivots are reported `right` bars late on the confirming bar.

## The 22 sources

Short names are the suggested module names. The "built-ins named" column is a text scan (it can miss a built-in used through a variable or over-report one in dead code): confirm by reading. Source 11 (ai_trend_det)
is blocked: it imports two libraries that are not held; do not port it until the lead says so. Sources 4 (cm_ultima: `security`, other-bar-size switch) and 7 (hull_suite: `security`) and 19 (ut_bot: `security` / Heikin-Ashi) have multi-bar-size
branches: port the default (chart bar size) path and put the rest in OPEN_POINTS.md; `request.security` is NOT implemented in `pine_ta`.

| # | short (`ind_<short>.py`) | source file (private folder `/home/user/owner_private/indicators/videos/`) | Pine | sha256 (first 12) | built-ins named in the code (by text scan) |
|---|---|---|---|---|---|
| 1 | supertrend | supertrend__KivancOzbilgic__v3.0.pine | 4 | 0e856ec4b920 | atr, nz, sma, tr |
| 2 | alphatrend | alphatrend__KivancOzbilgic__v3.0.pine | 5 | 04fa48af1130 | barssince, cross, crossover, crossunder, mfi, nz, rsi, sma, tr |
| 3 | chandelier | chandelier_exit__everget__vNA_owner_paste.pine | 6 | d505921fb4b9 | atr, highest, lowest, nz |
| 4 | cm_ultima | cm_ultimate_ma_mtf_v2__ChrisMoody__vNA.pine | none(v1) | 70dfa1242855 | cross, ema, rma, round, security, sma, sqrt, vwma, wma |
| 5 | cm_slingshot | cm_sling_shot__ChrisMoody__vNA.pine | none(v1) | 9d2ebdd8d880 | ema, tr |
| 6 | ott | optimized_trend_tracker__KivancOzbilgic__vNA_owner_paste.pine | 4 | 71b89d0071a5 | cross, crossover, crossunder, ema, linreg, nz, round, sma, sum, wma |
| 7 | hull_suite | hull_suite__InSilico__vNA_owner_paste.pine | 4 | 7d54f854626d | crossover, ema, round, security, sqrt, wma |
| 8 | nw_rqk | nadaraya_watson_rqk__jdehorty__vNA_owner_paste.pine | 5 | b5b8f79ba25b | crossover, crossunder |
| 9 | zlma_levels | zero_lag_ma_trend_levels__ChartPrime__vNA_owner_paste.pine | 5 | 11fe3b96e098 | atr, crossover, crossunder, ema, round |
| 10 | pro_scalper | pro_scalper_ai__BullByte__v1.0.1_owner_paste.pine | 6 | 161d1aab2a6c | change, ema, highest, hma, linreg, lowest, macd, nz, rma, round, rsi, security, sma, sqrt, stdev, wma |
| 11 | ai_trend_det | ai_trend_detector__Alien_Algorithms__vNA_owner_paste.pine | 6 | cefe544b0496 | atr, crossover, crossunder, ema, pivothigh, pivotlow, round, sqrt, stdev, sum |
| 12 | pattern_scan | pattern_scanner_ai__AlgoCode__v2.3_owner_paste.pine | 6 | 463861006713 | atr, avg, pivothigh, pivotlow, sma |
| 13 | ai_neural_trend | ai_neural_trend_predictor__identityKa__vNA_owner_paste.pine | 5 | 04192277285e | atr, hma, nz, sma, tr |
| 14 | ai_st_knn | ai_supertrend_knn__SatohK__vNA_owner_paste.pine | 5 | db93a302ccbe | crossover, crossunder, ema, highest, hma, linreg, lowest, nz, rma, round, rsi, sma, stdev, sum, supertrend, tr, wma |
| 15 | sr_logreg | sr_logistic_regression__fluxchart__vNA_owner_paste.pine | 6 | 73bbc7ff7f83 | atr, nz, pivothigh, pivotlow, rsi |
| 16 | ml_nn_engine | ml_neural_network_engine__Julien_Exe__vNA_owner_paste.pine | 6 | d41d99588750 | atr, change, ema, highest, linreg, nz, round, rsi, sma, sqrt, sum |
| 17 | ict_turtle | ict_turtle_soup__fluxchart__v1.0_owner_paste.pine | 5 | 47b3cd51e9f4 | atr, highest, lowest, nz |
| 18 | ict_unicorn | ict_unicorn__fluxchart__v3.0.pine | 5 | a253199b1015 | atr, cum, highest, lowest, nz, sma, sqrt, sum |
| 19 | ut_bot | ut_bot_alerts__QuantNomad_per_video__vNA_owner_paste.pine | 4 | 0bebd35937ee | atr, crossover, ema, heikinashi, iff, nz, security |
| 20 | tma_overlay | tma_overlay__ArtyFXC_per_video__vNA_owner_paste.pine | 4 | 00ab00f1b5be | ema, sma |
| 21 | ml_adaptive_st | ml_adaptive_supertrend__AlgoAlpha__vNA_owner_paste.pine | 5 | 5ebc97585f97 | atr, crossover, crossunder, highest, lowest, nz |
| 22 | pivot_st | pivot_point_supertrend__LonesomeTheBlue__vNA_owner_paste.pine | 4 | 219a220b335b | atr, change, nz, pivothigh, pivotlow |

## Not implemented in `pine_ta` (and why)

`request.security` / `security` (needs a second bar series and merge rules: lookahead / gaps - port the single-bar-size path first), `timeframe.*`, `syminfo.*`, `barstate.*`, `input.*`, `str.*`, `array.*`, `matrix`,
and the drawing objects (`label`, `line`, `box`, `table`, `plot*`, `alert*`, `log.*`, `runtime.error`): not numeric built-ins; the numbers behind them are the port's job. `ta.dmi`, `ta.stoch`, `ta.obv`
are not used by any held source (the ADX, Stochastic RSI and OBV in `pro_scalper` are written out in the source from `ta.rma`, `ta.lowest`, `ta.highest`, `ta.change`).
