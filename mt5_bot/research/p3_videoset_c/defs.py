# -*- coding: utf-8 -*-
"""Section 3az part 2a (programme addendum 19): V7, AlphaTrend with the 200-EMA filter. Constants only. Loader rules, data hash and cost model are those of research/p3_videoset/defs.py."""
from __future__ import annotations

from pathlib import Path

from research.p3_videoset import defs as D0

MT5 = D0.MT5
ADDENDUM = MT5 / "library" / "00_phase3_programme_addendum19.md"
ADDENDUM_SHA = "912a533e57d11fbea94fd50bc8e7f6e84a2ad5c658b2f3e3ec781ad0078c2bd8"
LOADER_RULES, DATA_HASH, COST_MODEL = D0.LOADER_RULES, D0.DATA_HASH, D0.COST_MODEL
CELL_LIST, CELL_LIST_SHA = D0.CELL_LIST, D0.CELL_LIST_SHA
FAMILY = "s3az_videos_part2a"
RUN_E, RUN_F, RUN_G = "P3-0197", "P3-0198", "P3-0199"
REG_GZ = MT5 / "reports" / "registry_stage3az_c.csv.gz"
SCRATCH = Path("/tmp/claude-0/-home-user/d20c07a9-a7b0-516a-8c59-730b82d3dd32/scratchpad/videoset_c")
RUN_B_DIR = MT5 / "runs" / "P3-0194"

# indicator (published defaults)
AT_PERIOD, AT_MULT = 14, 1.0
EMA_SPAN, STOP_K, MAX_BARS, WARMUP = 200, 1.5, 1024, 250
CTRL_SEED_BASE = D0.CTRL_SEED
# the labelling reading of the publication (see alphatrend.py): off = 1 is the publication's own evaluation
LABEL_OFFSET_PUBLICATION, LABEL_OFFSET_WORDS = 1, 0

ROWS_E = {"E1": "D1", "E2": "H4", "E3": "H1"}
E_INSTRUMENTS = ("BTCUSD", "ETHUSD", "XAUUSD", "EURUSD", "USDJPY", "US500", "NAS100")
CELLS_F = [("D1", "long", "commodity"), ("D1", "recent", "commodity"), ("D1", "recent", "crypto"), ("D1", "long", "fx_cross"), ("D1", "long", "fx_major_minor"), ("D1", "long", "index"),
           ("H4", "recent", "commodity"), ("H4", "long", "fx_cross"), ("H4", "long", "fx_major_minor"), ("H4", "long", "index"),
           ("H1", "long", "fx_cross"), ("H1", "long", "fx_major_minor"), ("H1", "long", "index"), ("H1", "mixed", "commodity_metal"),
           ("M15", "long", "fx_cross"), ("M15", "long", "fx_major_minor"), ("M15", "long", "index")]
# row keys of the random streams (the addendum names none): E rows 201..203, F cells 300 + index in CELLS_F
def key_e(rid): return 200 + int(rid[1:])
def key_f(i): return 300 + i

RULES_TEXT = ("S3az | V7 | AlphaTrend (KivancOzbilgic v3.0, defaults: period 14, multiplier 1, MFI on tick volume) with the 200-EMA filter (register V13-D) | line, cross against its value 2 bars back and "
              "BUY / SELL labels as the publication evaluates them | long: BUY at this close and close above EMA200, short: SELL and close below | entry at the next open | stop 1.5 x the indicator's own range "
              "(SMA14 of the true range at the signal bar) from the fill, R in that distance | exit at the open after the opposite label, with or without the filter; reversal only if its own signal passes the filter | "
              "at most 1024 bars | first 250 bars no signal | cm-mt5-0.1, no financing in screening")
VIDEO_CLAIM = "video claim (not a result of this project): daily, 460 trades, win rate 34%, profit factor 2.03 against 1.44 for random entries, halves 2.11 and 1.93; 4-hour 1.47; only USDJPY lost"
