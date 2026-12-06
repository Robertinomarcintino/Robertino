# Open points: ut_bot (Pine v4)

- **Point:** the Heikin-Ashi input (default OFF). When on, the source is requested through `security` for a Heikin-Ashi candle type of the same symbol, bar size = the chart's own (`timeframe.period`), close value, lookahead off. `security` is not in the base.
- **Reading used in `ind_ut_bot.py`:** default path (source = close) ported; `heikin_ashi=True` raises `NotImplementedError`.
- **Other reading(s):** the request is on the chart's own bar size, so on closed historical bars it is most likely the Heikin-Ashi close of the same bar, `(o+h+l+c)/4` with the Heikin-Ashi recursion (`pine_ta.heikinashi` exists). On a live bar it can differ. Not enabled: the lead decides.
- **How the platform comparison settles it:** run the output-only copy with the input switched on and compare `stop` against the rebuilt stop fed with the Heikin-Ashi close.
- **Status:** open; not ported.

- **Point:** start-up of the stop. The previous stop is replaced by 0 when it is na (bar 0 and while the ATR is na). While the ATR is na the new stop is na (a max / min with na is na), so the stop is na until bar `atr_period - 1`; on that bar the "previous" value is 0, so the first valid stop is source minus distance (price above 0). The position state stays 0 until a cross of the (zero) previous stop, which cannot happen for positive prices, so `pos` is 0 until the first real cross.
- **Reading used:** literal port; na handling of max / min taken from the base (`na` if any argument is na; ASSUMED in the base, probe keys m_max_na / m_min_na).
- **How the platform comparison settles it:** `stop`, `pos` in the first `atr_period + 2` bars of a window that starts at the script's first bar.
- **Status:** open.

- **Point:** inputs. The sensitivity input defaults to the integer 1 (v4 input type from the default); the port accepts any number. Both inputs are published defaults (1, 10).
- **Status:** settled by the source.

- **Point:** `buy` / `sell` are the chart marks and the alert conditions (identical expressions). `bar_state` is the bar-colour state: +1 green, -1 red, 0 neither (source equal to stop or na).
- **Status:** settled by the source.

- **Point:** the length-one EMA of the source used for the crosses equals the source (alpha = 1); kept through `pine_ta.ema(src, 1)` for exactness, so the crosses are those of the source against the stop.
- **Status:** settled.

- **Information not available at the bar:** none found on the default path (no offsets, no last-bar drawings). With the Heikin-Ashi input on, the request with lookahead off can show a different value on the live bar than after it closes.
- **Volume:** not used.
- **Base remark:** the leading-NaN-bars case is not in the test: `pine_ta.tr(handle_na=True)` and `pine_ref.tr(handle_na=True)` differ when the previous close is na away from bar 0 (see supertrend.md).
