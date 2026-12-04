# -*- coding: utf-8 -*-
"""s3as shared pieces: frozen hashes, symbol preparation (M1 bars, cost-model spread, session table), parts, financing inputs."""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import m1loader  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_settle import settle as ST  # noqa: E402
from research.p3_trend import libz  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402

ADDENDUM = MT5 / "library" / "00_phase3_programme_addendum10.md"
ADDENDUM_SHA = "ae2a8392a4afceadd785667735aa58d673d6a38146d317484830ce58a5bcca2e"
M1_RULES_SHA = "885492623f07f45985034d61a938dda6afb0323dea2f11ed17f23887c37479c4"
BOUNDARY = 1577836800                     # 2020-01-01, s3ap: cocoa unit and soft cell
BOUNDARY_FILE = MT5 / "research" / "p3_lastbar" / "tables" / "lb1_P3-0152_boundaries.csv"
SOFTS = ("Cocoa", "Coffee", "Sugar", "Cotton", "LDSugar")
UNITS = {"cocoa": ("Cocoa",), "soft": SOFTS}
FAMILY = "s3as_settlement_spike"
COST_MODEL = dl.COST_MODEL
SPREAD_FIELD_TABLE = MT5 / "research" / "p1_m1" / "tables" / "spread_field_by_year.tsv"
PLACEHOLDER_TOP1 = 0.95                   # RD-14


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def assert_frozen() -> dict:
    a = sha(ADDENDUM)
    assert a == ADDENDUM_SHA, "addendum 10 hash %s" % a
    r = hashlib.sha256(m1loader.M1_RULES.encode()).hexdigest()
    assert r == M1_RULES_SHA, "M1 rules changed: %s" % r
    b = pd.read_csv(BOUNDARY_FILE, comment="#").set_index("cell")["boundary_epoch"]
    assert int(b["cocoa"]) == BOUNDARY and int(b["soft"]) == BOUNDARY, "s3ap boundaries differ from the ones used here"
    dh = m1loader.m1_data_hash()
    return {"addendum10_sha256": a, "m1_rules_sha256": r, "m1_data_hash": dh, "spread_tsv_sha256": sha(C.SPREAD_TSV), "boundary_epoch": BOUNDARY}


def placeholder_years() -> dict:
    """{(symbol, year): True if the bars' spread field is a placeholder (top-1 value share >= 0.95)}."""
    d = pd.read_csv(SPREAD_FIELD_TABLE, sep="\t")
    return {(r.symbol, int(r.year)): bool(r.top1_share >= PLACEHOLDER_TOP1) for r in d.itertuples(index=False)}


class Sym:
    """Arrays and the session table of one symbol."""

    def __init__(self, sym: str):
        self.sym = sym
        df = m1loader.load_m1_bars(sym, period="discovery")
        assert df["time"].iloc[-1] < m1loader.SEALED_FROM
        self.df_attrs = dict(df.attrs)
        self.t = wr_i(df["time"])
        self.o, self.h, self.l, self.c, self.v = (ST.wr(df[k]) for k in ("open", "high", "low", "close", "tick_volume"))
        self.field = ST.wr(df["spread"])
        self.point = float(df.attrs["point"])
        st, _ = C.cost_tables()
        hourly, ov = H.hourly_table(st, sym)
        pts, _ok = V.effective_spread_d035(hourly, ov, self.t, "M1")
        assert abs(float(st.points[sym]) - self.point) < 1e-12, "point differs between the loader and the cost table"
        self.sp = ST.wr(pts * float(st.points[sym]))
        comm, known = C.commission_price_table(sym)
        self.comm = float(comm[sym])
        self.comm_known = bool(known)
        self.zero = np.zeros(len(self.t))
        tab = ST.build_sessions(self.t, self.o, self.h, self.l, self.c, self.v, T.atr14)
        tab = ST.add_levels(tab, self.h, self.l, self.o)
        tab.insert(0, "symbol", sym)
        tab["t_entry"] = np.where(tab["e"] >= 0, self.t[np.maximum(tab["e"].to_numpy(), 0)], -1)
        tab["year"] = pd.to_datetime(tab["Lt"] - 60, unit="s").dt.year
        tab["part"] = np.where(tab["t_entry"] < BOUNDARY, "A", "B")
        self.tab = tab
        self.fs = libz.finance_spec(sym)
        ratios = self.fs["ratios"] if self.fs else [0.0] * 7
        self.M, self.W, self.CP = T.bar_cumulatives(self.t, self.c, ratios)

    def ok(self) -> pd.DataFrame:
        return self.tab[self.tab["status"] == "ok"]


def wr_i(a):
    return np.array(a, dtype=np.int64, copy=True, order="C")


def session_inventory(sd: Sym) -> dict:
    """counts of the session table (the sessions used and dropped, readings RD-1 .. RD-6)."""
    tb = sd.tab
    v = tb[tb["n"] >= ST.MIN_BARS]
    last_min = ((sd.t[v["E"].to_numpy()] % 86400) // 60).astype(int)
    mode = int(pd.Series(last_min).mode().iloc[0])
    ok = tb[tb["status"] == "ok"]
    return {"symbol": sd.sym, "sessions_total": len(tb), "sessions_lt300_bars": int((tb["status"] == "short").sum()), "valid_sessions": len(v),
            "dropped_no_D_first14": int((tb["status"] == "no_D").sum()), "dropped_no_spike": int((tb["status"] == "no_spike").sum()),
            "dropped_no_next_session": int((tb["status"] == "no_next").sum()), "dropped_no_entry": int((tb["status"] == "no_entry").sum()),
            "sessions_used": len(ok), "usual_last_bar_hhmm": "%02d:%02d" % (mode // 60, mode % 60),
            "sessions_last_bar_not_usual": int((last_min != mode).sum()), "used_last_bar_not_usual": int((((sd.t[ok["E"].to_numpy()] % 86400) // 60) != mode).sum()),
            "used_entry_bar_is_L-1": int((sd.t[ok["e"].to_numpy()] != ok["Lt"].to_numpy() - 120).sum()),
            "used_no_bar_at_L-3": int((ok["b3"] < 0).sum()), "used_DC_none": int((ok["DC"] == 0).sum()), "used_DP_none": int((ok["DP"] == 0).sum()),
            "used_DH_none": int((ok["DH"] == 0).sum()), "used_DD_none": int((ok["DD"] == 0).sum()), "used_RV_undefined": int(ok["rv"].isna().sum()),
            "used_next_session_lt300": int(ok["short_next"].sum()), "used_xC_fallback": int(ok["fbC"].sum()), "used_xO_fallback": int(ok["fbO"].sum()),
            "max_gap_to_next_session_days": float(((ok["nS"].map(lambda i: sd.t[i]) - (ok["Lt"] - 60)) / 86400).max()),
            "first_session": str(pd.to_datetime(int(sd.t[0]), unit="s").date()), "last_session": str(pd.to_datetime(int(sd.t[-1]), unit="s").date()),
            "used_part_A": int((ok["part"] == "A").sum()), "used_part_B": int((ok["part"] == "B").sum())}
