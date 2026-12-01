# TradingView MCP tool log (P2-0001)

Verbatim records of tool behaviour. Times are session order, not wall clock.

1. validate-pine-script on reference/cz_v3_4.pine (unmodified, full source): {"errors":[],"success":true,"valid":true,"warnings":[]}
2. search-symbols: OANDA:XAUUSD listed ("Gold", commodity). PEPPERSTONE:NAS100 listed ("US Tech 100 Index", index). OANDA:EURUSD not in fuzzy results but get-ohlcv resolves it ("EUR/USD").
3. get-ohlcv summary probes: EURUSD 1h count=5000 -> first_t 1770872400 (2026-02-12T05:00Z) .. last_t 1796126400, has_more=true.
   EURUSD 15m count=8000 -> first_t 1785987900 .. last_t 1796128200, has_more=true.
   Limits quoted by tool: max 5000 bars/call rows, 8000 columns; results larger than the MCP token limit are auto-saved to a file by the harness.
   Notice at the time: "More than half of your daily tool-call quota has been used."
4. run-pine-backtest OANDA:EURUSD 1h (include_trades=200, full source) ->
   tool_pre_invoke blocked by plugin ToolQuotaPlugin: TOOL_QUOTA_EXCEEDED - Tool call quota exceeded (You've reached your daily usage limit, and a 10-minute MCP cooldown has been enabled. Increase your usage limits to 50 calls per minute and 500 calls per day with the AI Add-on: https://www.tradingview.com/chart/?order_ai_addon=ai_addon&source=mcp)
5. After ~3 more cooldown-blocked probes (each returned "MCP cooldown is currently active. You can make another call in N mins"), a probe made after the cooldown lifted returned:
   tool_pre_invoke blocked by plugin ToolQuotaPlugin: TOOL_QUOTA_EXCEEDED - Tool call quota exceeded (You've reached your daily usage limit, and a 10-minute MCP cooldown has been enabled. Increase your usage limits to 50 calls per minute and 500 calls per day with the AI Add-on: https://www.tradingview.com/chart/?order_ai_addon=ai_addon&source=mcp)
   => the DAILY quota is exhausted; the cooldown re-arms immediately. No further TradingView calls were attempted (not circumvented).
Calls that succeeded this session: 1 validate, 3 search-symbols (+1 filtered), 6 get-ohlcv (2 probes of 3 bars, 2 summary probes, 1 daily 1500-bar pull saved as tv_bars/OANDA_EURUSD_1D_ohlcv_probe.json, 1 summary probe of 5000). Zero backtests and zero indicator runs succeeded.
Quota was already "more than half used" before this session started (notice in the 1st ohlcv result), so the budget available to the session was small.
