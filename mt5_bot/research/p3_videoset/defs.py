# -*- coding: utf-8 -*-
"""Section 3az part 1 (programme addendum 17): the videos' strategies V1..V4 as they are written, block A rows A1..A8 and the 20 cells of block B.
Constants only (no data access). Every value is the addendum's; the ones the addendum marks "LEAD'S" are named as such in READINGS."""
from __future__ import annotations

from pathlib import Path

MT5 = Path(__file__).resolve().parents[2]
ADDENDUM = MT5 / "library" / "00_phase3_programme_addendum17.md"
ADDENDUM_SHA = "e87bf30308d5624fad60e13bc6b2973d64143735bce107398e2b790dbd587e37"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
DATA_HASH = "8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0"
COST_MODEL = "cm-mt5-0.1"
FAMILY = "s3az_videos_part1"
CELL_LIST = MT5 / "research" / "p3_macross" / "cell_list.txt"
CELL_LIST_SHA = "4946a75db8b439e0500ea1a92ca55e0125fef7a33c549d584a25bfe1bc698522"      # as logged by P3-0174 (run_part1.py), the cell list of s3ar
CELLS_LOGGED = MT5 / "research" / "p3_macross" / "tables" / "ma_P3-0174_cells.csv"       # boundaries of the cells as the programme's run logged them
RUN_A, RUN_B = "P3-0193", "P3-0194"
REG_GZ = MT5 / "reports" / "registry_stage3az.csv.gz"

# exit reason codes (the same numbers as research/p3_macross/ma.py where they exist)
R_STOP, R_GAP, R_TIME, R_TRAIL, R_XC, R_UPPER = 1, 2, 4, 5, 6, 7
REASONS = {R_STOP: "stop", R_GAP: "gap_stop", R_TIME: "bar_limit_or_second_close", R_TRAIL: "channel_trail_stop", R_XC: "opposite_signal_at_open", R_UPPER: "close_in_upper_half"}
# kernel status codes
ST_TAKEN, ST_BLOCKED, ST_NOBAR, ST_BADA, ST_SPREAD, ST_STOPBEYOND, ST_NOFILL, ST_INCOMPLETE = 0, 1, 2, 3, 4, 5, 6, 9
STATUS_NAMES = {0: "taken", 1: "blocked_one_position", 2: "no_entry_bar", 3: "bad_atr", 4: "entry_hour_fails_spread_test", 5: "entry_price_at_or_beyond_stop",
                6: "stop_order_not_filled", 9: "data_ends_before_exit"}

# entry type and exit mode codes of the kernel
ET_MARKET, ET_STOP = 0, 1
XM_NONE, XM_SIG, XM_TRAIL, XM_V4 = 0, 1, 2, 3

DEFS = {
    "V1": {"name": "Twenty-bar breakout, long only", "sides": "long", "filter": "none", "exit": "channel_trail10", "stop_a": 2.0, "n_entry": 20, "n_trail": 10, "max_bars": 256},
    "V2": {"name": "Twenty-bar close breakout with the 200-EMA filter", "sides": "both", "filter": "ema200", "exit": "opposite_channel20", "stop_a": 1.5, "n_entry": 20, "ema": 200, "max_bars": 1024},
    "V3": {"name": "EMA 9 / 21 cross with the 200-EMA filter", "sides": "both", "filter": "ema200", "exit": "opposite_cross", "stop_a": 1.5, "fast": 9, "slow": 21, "ema": 200, "max_bars": 1024},
    "V4": {"name": "Close in the bottom fifth of the bar's range", "sides": "long", "filter": "none", "exit": "close_upper_half_else_next_close", "stop_a": 1.0, "low_frac": 0.20, "up_frac": 0.50, "max_bars": 2},
}
DEF_ORDER = ("V1", "V2", "V3", "V4")

RULES_TEXT = {
    "V1": "S3az | V1 | twenty-bar breakout, long only (register V06-A) | while flat a buy stop each bar at the highest high of the previous 20 bars (fills when ask reaches it, at the open if the bar opens beyond it; "
          "the open of the filling bar is not tested against the stop) | initial stop 2 A below the fill, A = ATR(20) of the bar before the fill | from the next bar the stop is the higher of the initial stop and the lowest "
          "low of the previous 10 bars | at most 256 bars | long only, no adding | no floor and no cap on the stop distance | cm-mt5-0.1, D-035 entry test, no financing in screening",
    "V2": "S3az | V2 | twenty-bar close breakout with the 200-EMA filter (register V13-A) | long: bar closes above the highest high of the previous 20 bars (signal bar excluded) and above EMA200 of closes; "
          "short mirror | entry at the next open | stop 1.5 A from the fill, A = ATR(20) of the signal bar | exit at the open after a bar closes beyond the opposite end of the previous-20-bar channel, with or without "
          "the filter; a new position in the other direction at the same open only if its own signal passes the filter | at most 1024 bars | both sides, one position | cm-mt5-0.1, no financing in screening",
    "V3": "S3az | V3 | EMA 9 / 21 cross with the 200-EMA filter (register V13-B) | long: EMA9 above EMA21 at this close and not above at the previous close, close above EMA200; short mirror | entry at the next "
          "open | stop 1.5 A from the fill, A = ATR(20) of the signal bar | exit at the open after the opposite cross, with or without the filter; reversal at that open only if its own signal passes the filter | "
          "at most 1024 bars | both sides, one position | cm-mt5-0.1, no financing in screening",
    "V4": "S3az | V4 | close in the bottom fifth of the bar's range (register V01-E) | signal: range > 0 and (close - low) / (high - low) <= 0.20 | long at the next open | stop = the signal bar's low minus 1 A "
          "(A = ATR(20) of the signal bar) | exit at the close of the entry bar if (close - low) / (high - low) >= 0.50 of that bar, otherwise at the close of the following bar | long only | no floor and no cap on the "
          "stop distance | cm-mt5-0.1, no financing in screening",
}
SHORT_EXIT = {"V1": "EC10", "V2": "XO20", "V3": "XC93", "V4": "X2"}
SHORT_FILTER = {"V1": "none", "V2": "ema200", "V3": "ema200", "V4": "none"}
LONG_ONLY = {"V1", "V4"}

# the video's own claims (reported next to the results, marked as the video's claim)
VIDEO_CLAIMS = {
    "V1": "video claim (not a result of this project): 2016 to 2026, five markets, 346 trades, 27.3% a year, largest drawdown 37.6%",
    "V2": "video claim (not a result of this project): daily, 430 trades, profit factor 2.11 against 1.46 for random entries",
}

# block A: row id -> (definition, bar size, instruments in the order of the addendum)
ROWS_A = {
    "A1": ("V1", "D1", ("US500", "NAS100", "XAUUSD", "XAGUSD", "BTCUSD")),
    "A2": ("V2", "D1", ("BTCUSD", "ETHUSD", "XAUUSD", "EURUSD", "USDJPY", "US500", "NAS100")),
    "A3": ("V2", "H4", ("BTCUSD", "ETHUSD", "XAUUSD", "EURUSD", "USDJPY", "US500", "NAS100")),
    "A4": ("V2", "H1", ("BTCUSD", "ETHUSD", "XAUUSD", "EURUSD", "USDJPY", "US500", "NAS100")),
    "A5": ("V3", "D1", ("BTCUSD", "ETHUSD", "XAUUSD", "EURUSD", "USDJPY", "US500", "NAS100")),
    "A6": ("V3", "H4", ("BTCUSD", "ETHUSD", "XAUUSD", "EURUSD", "USDJPY", "US500", "NAS100")),
    "A7": ("V3", "H1", ("BTCUSD", "ETHUSD", "XAUUSD", "EURUSD", "USDJPY", "US500", "NAS100")),
    "A8": ("V4", "D1", ("US500", "JPN225")),
}

# block B: the 20 cells of the addendum (tf, track, group)
CELLS_B = [
    ("D1", "long", "commodity"), ("D1", "recent", "commodity"), ("D1", "recent", "crypto"), ("D1", "long", "fx_cross"), ("D1", "long", "fx_major_minor"), ("D1", "long", "index"),
    ("H4", "long", "commodity"), ("H4", "recent", "commodity"), ("H4", "long", "crypto"), ("H4", "recent", "crypto"), ("H4", "long", "fx_cross"), ("H4", "long", "fx_major_minor"),
    ("H4", "long", "index"),
    ("H1", "long", "fx_cross"), ("H1", "long", "fx_major_minor"), ("H1", "long", "index"), ("H1", "mixed", "commodity_metal"),
    ("M15", "long", "fx_cross"), ("M15", "long", "fx_major_minor"), ("M15", "long", "index"),
]

# survivor rule of s3c (research/p3_setups/sim/stats.py holds the same numbers; asserted in the tests)
A_T_MIN, B_T_MIN, SHARE_MIN = 3.0, 2.0, 0.60
A_N_MIN, A_N_MIN_D1, B_N_MIN, B_N_MIN_D1 = 200, 60, 60, 30

CTRL_SETS = 100
BENCH_SETS = 500
CTRL_SEED = 20261221          # base seed of the block C controls (per row and instrument: see control.seed_for)
BENCH_SEED = 20261207         # base seed of the s3c benchmark (research/p3_setups/sim/randbench.SEED)

READINGS = [
    "R1 V1: the buy-stop price of bar j is the highest high of bars j-20..j-1 (as I9 of s3f); A of bar j-1; the open of the filling bar is not tested against the stop; the stop counts in the filling bar when its low touches it.",
    "R2 V1: the channel trail is the lowest low of the 10 bars ending at the last closed bar (as exit EC of s3f), raised only; effective from the next bar.",
    "R3 V2 / V3: EMA = ewm(span, adjust=False, min_periods=span) of closes (as research/p3_macross/ma.py); a signal needs every value it uses to be defined.",
    "R4 V3: 'not above at the previous close' = EMA9 <= EMA21 at the previous close (both defined); the short cross mirrors it (EMA9 < EMA21 now, EMA9 >= EMA21 at the previous close).",
    "R5 V2 / V3: a position exits at the open of bar k+1 when bar k closes beyond the opposite end of the channel (V2) or completes the opposite cross (V3); the entry bar's own close counts. A signal bar is acted on only when flat at its close or "
    "when the position exits at the next open by this rule; a position closed by a stop gap at an open without such an exit signal blocks that open.",
    "R6 V4: a signal whose entry price (next open + spread) is at or below the stop price (signal low - 1 A) has no valid risk distance and is not taken (status entry_price_at_or_beyond_stop, counted).",
    "R7 V4: a bar with high = low is never in the upper half; the signal bar needs range > 0.",
    "R8 Nights held and the financing estimate are those of research/p3_macross (nights counted at the exit moment; today's swap table as it is, tab in research/p3_trend/trend.financing_price).",
]
