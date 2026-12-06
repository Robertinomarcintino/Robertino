# Open points: tma_overlay (Pine version 4)

- **Point:** session shading depends on an exchange time zone (default America/Chicago; options Sydney, Tokyo, Frankfurt, London, UTC, New York, Chicago). The script converts the bar's open time with the zone's calendar (year, month, day, weekday) and builds the start and end of the session on that local day. To reproduce it exactly you need: (a) `bars["t"]` = the bar OPEN time as true unix seconds in UTC; (b) the zone's rules for the whole date range (daylight saving included) identical to the platform's database.
- **Reading used in `ind_tma_overlay.py`:** both flags (`session_analysis` = from analysis start 07:00 to session end 12:00, `session_main` = from 08:30 to 12:00, bounds inclusive, weekday switches as in the source) are computed with the standard-library `zoneinfo` (this machine's IANA data), ASSUMED to equal the platform. Switch: `show_session=False` returns zeros; `tz` selects the zone.
- **Other reading(s):** if the project's `t` is broker server time written as if it were UTC (not known to the author of this port), every flag is shifted by the broker's offset and wrong; in that case the flags must not be used until the offset rule is known. Wall-clock times inside a daylight-saving gap or repeated hour: the port uses the first occurrence / the offset before the change (as `datetime` with fold 0); the platform's rule is not known. None of the default times (07:00, 08:30, 12:00) fall into a gap of the listed zones.
- **How the platform comparison settles it:** keys `session_analysis`, `session_main` on a window that contains a daylight-saving change (March and November for Chicago) and a weekend, on an hourly chart; on D1 bars the flags are 0 almost everywhere (the bar open time of a daily bar is not inside the session), so compare on H1 or lower.
- **Status:** open; ported, not verified against the platform.

- **Point:** the four smoothed averages start with an SMA seed. The source tests whether the previous value of the variable is `na`; on bar 0 it is, so the value is the SMA (which is `na` until bar len-1). Result: first value on bar len-1, then (prev*(len-1) + close)/len. After an `na` close the value is `na` and the next bar re-seeds with the SMA (needs a clean window).
- **Reading used:** literal reading of the history reference (previous value of the re-assigned variable, not the initial 0.0). ASSUMED, no switch (this is the standard meaning of a history reference on the first bar).
- **Status:** open (first 200 bars of the smma_200 line show it).

- **Point:** inputs. Lengths 21 / 50 / 100 / 200 and the sources are fixed in the source (their input calls are commented out), so they are not inputs on the platform; they are keyword arguments here only for tests. The switches (show 100 line, trend fill, strike marks, engulfing marks, session, weekdays) only show / hide; outputs are not gated by the three-bar, engulfing, trend-fill and 100-line switches (all default on). The session switch and the weekday switches change the value of the session flags and are applied (defaults: Mon-Fri on, Sat and Sun off, session on).
- **Reading used:** as stated.

- **Point:** trend fill. The fill colour is green when EMA(2) > smma_200, red when below, none when equal or `na`. Exposed as `trend_fill` +1 / -1 / 0. There is no relation to the order of the other three averages.

- **Point:** the three-bar marks. The condition compares the CLOSE of the current bar with the OPEN of the bar one back (not with the current open). Ported literally. Marks sit on the confirming bar (the current bar), no shift.
- **Point:** the engulfing marks use `<=` / `>=` against the previous close and strict `<` / `>` against the previous open, ported literally. The two alert conditions of the script are the same conditions (`engulf_bull`, `engulf_bear`).

- **Information not available at the bar:** none found (no offsets, no last-bar logic, no security). The script is evaluated on every tick of the live bar; closed-bar values are reported.
- **Not ported:** nothing. Drawing details (fill colours, label texts, shape sizes) are not outputs.
- **Volume:** no dependence.
