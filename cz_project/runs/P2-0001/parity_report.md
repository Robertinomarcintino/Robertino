# P2-0001 TradingView parity report

Reference: `reference/cz_v3_4.pine` (unmodified, compiled by TradingView validate-pine-script with 0 errors / 0 warnings).
Every number below is computed from files in `tv_bars/` (raw TradingView MCP results) by `sim/tv_parity.py`;
the machine-readable twin is `runs/P2-0001/parity_results.json`.
Criteria (PREREG 12c): identical trade count, >=98% entry and >=98% exit timestamps matching, net PnL within 2%.

**PHASE 2 GATE: NOT PASSED - no cell could be run.** TradingView MCP daily quota was exhausted (see `runs/P2-0001/tv_tool_log.md` for the verbatim error); no backtest or bar pull for the 6 cells exists. No number in this report is estimated.

| Symbol | TF | Bars | Date range (UTC) | TV trades | Replica trades | Entry match % | Exit match % | TV net PnL | Replica net PnL | PnL diff % | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| OANDA:EURUSD | 60 | - | - | - | - | - | - | - | - | - | NOT RUN (FileNotFoundError: OANDA_EURUSD_60) |
| OANDA:EURUSD | 15 | - | - | - | - | - | - | - | - | - | NOT RUN (FileNotFoundError: OANDA_EURUSD_15) |
| PEPPERSTONE:NAS100 | 60 | - | - | - | - | - | - | - | - | - | NOT RUN (FileNotFoundError: PEPPERSTONE_NAS100_60) |
| PEPPERSTONE:NAS100 | 15 | - | - | - | - | - | - | - | - | - | NOT RUN (FileNotFoundError: PEPPERSTONE_NAS100_15) |
| OANDA:XAUUSD | 60 | - | - | - | - | - | - | - | - | - | NOT RUN (FileNotFoundError: OANDA_XAUUSD_60) |
| OANDA:XAUUSD | 15 | - | - | - | - | - | - | - | - | - | NOT RUN (FileNotFoundError: OANDA_XAUUSD_15) |

## OANDA:EURUSD 60
Not run: FileNotFoundError: OANDA_EURUSD_60

## OANDA:EURUSD 15
Not run: FileNotFoundError: OANDA_EURUSD_15

## PEPPERSTONE:NAS100 60
Not run: FileNotFoundError: PEPPERSTONE_NAS100_60

## PEPPERSTONE:NAS100 15
Not run: FileNotFoundError: PEPPERSTONE_NAS100_15

## OANDA:XAUUSD 60
Not run: FileNotFoundError: OANDA_XAUUSD_60

## OANDA:XAUUSD 15
Not run: FileNotFoundError: OANDA_XAUUSD_15
