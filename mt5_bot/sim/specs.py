"""Instrument facts read from the export (never from memory) for the event simulator.

``load_specs(export_small_dir)`` reads ``symbols_static.tsv`` and ``sessions.tsv`` of the export and
returns ``{symbol: SymbolSpec}``. Times are raw server time (epoch seconds of the naive datetime read
as UTC); weekday numbering of the export is 0 = Sunday (``SYMBOL_SWAP_SUNDAY..SATURDAY``,
``sessions.tsv day_of_week``): ``weekday_sun0(t) = (t // 86400 + 4) % 7``.

Commission (``Commission``) comes from the table ``research/p1_data_inventory/commission_published.csv``
(``basis`` column) in its per-unit rule form, and from the measured table of the phase-2 bench where one
exists (EURUSD: 3.50 USD per lot per side = 7.00 round trip, run P2-0004):
  per_lot_side    amount in account currency per lot per side (forex 3.50 USD)
  per_share_side  amount in account currency per share (= lot x contract size) per side (US 0.02 USD)
  pct_value_side  percent of the trade value (lots x contract x price, in profit currency) per side
                  (UK / Germany 0.10 %, Australia 0.07 %)
  none            spread-only market, established zero
  unknown         not established: charged as 0 and ``commission_established`` is False; results
                  must carry that flag.

Swap (``swap_amount``): mode 0 none; mode 1 points (ratio x swap points x point x contract x lots,
checked against the tester: EURUSD short +1.42 per night per lot); modes 5 and 6 annual percent of the
position value / 360 per weighted night (5 = price at charging time, 6 = price at position open). Any
other mode raises ``NotImplementedError`` naming the mode.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

MT5 = Path(__file__).resolve().parents[1]
DEFAULT_COMMISSION_CSV = MT5 / "research" / "p1_data_inventory" / "commission_published.csv"
DEFAULT_MEASURED_CSV = MT5 / "runs" / "P2-0004" / "commission_measured.csv"

SWAP_MODES_SUPPORTED = (0, 1, 5, 6)
MARGIN_CALC_MODES_SUPPORTED = (0, 2, 5)


def weekday_sun0(t) -> int:
    """0 = Sunday .. 6 = Saturday, of raw server time ``t`` (epoch seconds)."""
    return int((int(t) // 86400 + 4) % 7)


@dataclass(frozen=True)
class Commission:
    kind: str = "unknown"          # per_lot_side | per_share_side | pct_value_side | none | unknown
    amount: float = 0.0
    established: bool = False
    source: str = ""               # "published" | "measured" | ""
    basis: str = ""
    round_trip_points: float | None = None

    def per_side(self, lots: float, contract_size: float, price: float, conv: float = 1.0) -> float:
        """Commission of ONE deal in account currency (positive = cost). ``price`` in profit currency,
        ``conv`` = account currency per unit of profit currency (used by the percent rule only)."""
        k = self.kind
        if k == "per_lot_side":
            return self.amount * lots
        if k == "per_share_side":
            return self.amount * lots * contract_size
        if k == "pct_value_side":
            return self.amount / 100.0 * lots * contract_size * price * conv
        return 0.0


@dataclass(frozen=True)
class SymbolSpec:
    name: str
    file_name: str = ""
    contract_size: float = 1.0
    point: float = 0.0
    digits: int = 0
    tick_size: float = 0.0
    volume_min: float = 0.01
    volume_step: float = 0.01
    volume_max: float = 100.0
    currency_base: str = ""
    currency_profit: str = ""
    currency_margin: str = ""
    calc_mode: int = 0
    swap_mode: int = 0
    swap_long: float = 0.0
    swap_short: float = 0.0
    swap_ratios: tuple = (0.0,) * 7          # Sunday .. Saturday; ratio of the weekday that ENDS
    swap_rollover3days: int = 0
    margin_rate_initial_buy: float = 0.0
    margin_rate_initial_sell: float = 0.0
    margin_rate_maintenance_buy: float = 0.0
    margin_rate_maintenance_sell: float = 0.0
    trade_mode: int = 4
    # trade sessions per weekday (0 = Sunday): tuple of 7 tuples of (from_seconds, to_seconds)
    trade_sessions: tuple = ((),) * 7
    sessions_known: bool = False
    commission: Commission = field(default_factory=Commission)

    @property
    def commission_established(self) -> bool:
        return self.commission.established

    def is_trade_open(self, t) -> bool:
        return is_trade_open(self, t)

    def value_per_point_lot(self) -> float:
        """Profit-currency value of a one point move for one lot (contract size x point)."""
        return self.contract_size * self.point


# --------------------------------------------------------------------------------------------- sessions
def is_trade_open(spec: SymbolSpec, t) -> bool:
    """True if raw server time ``t`` lies inside a trade session of the symbol: from <= seconds-of-day < to.
    A symbol with no session rows in the export (``sessions_known`` False) is treated as always open."""
    if not spec.sessions_known:
        return True
    t = int(t)
    sec = t % 86400
    for a, b in spec.trade_sessions[(t // 86400 + 4) % 7]:
        if a <= sec < b:
            return True
    return False


def next_open_time(spec: SymbolSpec, t) -> int:
    """Earliest time >= ``t`` at which the symbol can be traded (``t`` itself if open now).
    Raises ValueError if the symbol has no trade session in the next 8 days."""
    t = int(t)
    if is_trade_open(spec, t):
        return t
    day0 = (t // 86400) * 86400
    for k in range(9):
        base = day0 + 86400 * k
        for a, b in sorted(spec.trade_sessions[(base // 86400 + 4) % 7]):
            start = base + a
            if start >= t:
                return start
            if start < t < base + b:       # pragma: no cover (covered by is_trade_open)
                return t
    raise ValueError("%s has no trade session within 8 days after %d" % (spec.name, t))


# --------------------------------------------------------------------------------------------- swap
def swap_amount(spec: SymbolSpec, direction: int, lots: float, ratio: float, price: float,
                open_price: float | None = None, conv: float = 1.0) -> float:
    """Swap of ONE weighted night for ``lots`` in ACCOUNT currency (negative = paid). ``ratio`` is the
    weekday ratio (3 for the triple night); ``price`` is the current price, ``open_price`` the position's
    open price (mode 6); ``conv`` is account currency per unit of profit currency."""
    mode = spec.swap_mode
    if mode not in SWAP_MODES_SUPPORTED:
        raise NotImplementedError("swap mode %d of %s is not implemented (supported: %s)"
                                  % (mode, spec.name, SWAP_MODES_SUPPORTED))
    if mode == 0 or ratio == 0:
        return 0.0
    rate = spec.swap_long if direction > 0 else spec.swap_short
    if mode == 1:
        return ratio * rate * spec.point * spec.contract_size * lots * conv
    px = price if mode == 5 else (open_price if open_price is not None else price)
    return ratio * rate / 100.0 / 360.0 * lots * spec.contract_size * px * conv


# --------------------------------------------------------------------------------------------- commission
_RE_LOT = re.compile(r"([0-9.]+)\s*([A-Z]{3})\s+per lot per side")
_RE_SHARE = re.compile(r"([0-9.]+)\s*([A-Z]{3})\s+per share per side")
_RE_PCT = re.compile(r"([0-9.]+)\s*%\s+per side")


def parse_commission_basis(basis: str, round_trip_points=None) -> Commission:
    b = str(basis or "").strip()
    rt = None if round_trip_points is None or pd.isna(round_trip_points) else float(round_trip_points)
    if not b.startswith("published"):
        return Commission("unknown", 0.0, False, "", b, rt)
    m = _RE_LOT.search(b)
    if m:
        return Commission("per_lot_side", float(m.group(1)), True, "published", b, rt)
    m = _RE_SHARE.search(b)
    if m:
        return Commission("per_share_side", float(m.group(1)), True, "published", b, rt)
    m = _RE_PCT.search(b)
    if m:
        return Commission("pct_value_side", float(m.group(1)), True, "published", b, rt)
    if "spread-only" in b:
        return Commission("none", 0.0, True, "published", b, rt)
    return Commission("unknown", 0.0, False, "", b, rt)


def load_commissions(commission_csv=None, measured_csv=None) -> dict:
    """{symbol: Commission}. Published rules first; symbols in the measured table (per lot round trip
    in account currency, from the bench) override with source "measured"."""
    out = {}
    p = Path(commission_csv) if commission_csv is not None else DEFAULT_COMMISSION_CSV
    if p.is_file():
        df = pd.read_csv(p, dtype={"symbol": str})
        for sym, basis, rt in zip(df["symbol"], df["basis"], df["round_trip_commission_points"]):
            out[sym] = parse_commission_basis(basis, rt)
    m = Path(measured_csv) if measured_csv is not None else DEFAULT_MEASURED_CSV
    if m.is_file():
        df = pd.read_csv(m, dtype={"symbol": str})
        for sym, rt_acc, rt_pts in zip(df["symbol"], df["round_trip_commission_account_ccy_per_lot"],
                                       df["round_trip_commission_points"]):
            out[sym] = Commission("per_lot_side", float(rt_acc) / 2.0, True, "measured",
                                  "measured in bench: %.2f per lot round trip" % float(rt_acc), float(rt_pts))
    return out


# --------------------------------------------------------------------------------------------- loader
def _f(x) -> float:
    return float(x) if str(x).strip() != "" else 0.0


def load_specs(export_small_dir, symbols=None, commission_csv=None, measured_csv=None,
               with_commission: bool = True) -> dict:
    """Read ``symbols_static.tsv`` and ``sessions.tsv`` from ``export_small_dir`` -> {name: SymbolSpec}.
    ``symbols`` restricts the result (a missing symbol raises KeyError)."""
    d = Path(export_small_dir)
    st = pd.read_csv(d / "symbols_static.tsv", sep="\t", dtype=str, keep_default_na=False)
    st = st.drop_duplicates(subset=["name"], keep="last")
    if symbols is not None:
        symbols = list(symbols)
        missing = [s for s in symbols if s not in set(st["name"])]
        if missing:
            raise KeyError("symbols not in %s: %s" % (d / "symbols_static.tsv", missing))
        st = st[st["name"].isin(symbols)]
    ses = pd.read_csv(d / "sessions.tsv", sep="\t", dtype={"symbol": str})
    ses = ses[(ses["kind"] == "trade") & ses["symbol"].isin(set(st["name"]))]
    sess = {}
    for sym, dow, a, b in zip(ses["symbol"], ses["day_of_week"], ses["from_seconds"], ses["to_seconds"]):
        sess.setdefault(sym, [[] for _ in range(7)])[int(dow)].append((int(a), int(b)))
    comm = load_commissions(commission_csv, measured_csv) if with_commission else {}
    out = {}
    for row in st.to_dict("records"):
        name = row["name"]
        wk = sess.get(name)
        trade_sessions = tuple(tuple(sorted(x)) for x in wk) if wk else ((),) * 7
        ratios = tuple(_f(row["SYMBOL_SWAP_" + n]) for n in
                       ("SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"))
        out[name] = SymbolSpec(
            name=name, file_name=row.get("file_name", ""),
            contract_size=_f(row["SYMBOL_TRADE_CONTRACT_SIZE"]), point=_f(row["SYMBOL_POINT"]),
            digits=int(_f(row["SYMBOL_DIGITS"])), tick_size=_f(row["SYMBOL_TRADE_TICK_SIZE"]),
            volume_min=_f(row["SYMBOL_VOLUME_MIN"]), volume_step=_f(row["SYMBOL_VOLUME_STEP"]),
            volume_max=_f(row["SYMBOL_VOLUME_MAX"]),
            currency_base=row["SYMBOL_CURRENCY_BASE"], currency_profit=row["SYMBOL_CURRENCY_PROFIT"],
            currency_margin=row["SYMBOL_CURRENCY_MARGIN"],
            calc_mode=int(_f(row["SYMBOL_TRADE_CALC_MODE"])), swap_mode=int(_f(row["SYMBOL_SWAP_MODE"])),
            swap_long=_f(row["SYMBOL_SWAP_LONG"]), swap_short=_f(row["SYMBOL_SWAP_SHORT"]),
            swap_ratios=ratios, swap_rollover3days=int(_f(row["SYMBOL_SWAP_ROLLOVER3DAYS"])),
            margin_rate_initial_buy=_f(row["margin_rate_initial_buy"]),
            margin_rate_initial_sell=_f(row["margin_rate_initial_sell"]),
            margin_rate_maintenance_buy=_f(row["margin_rate_maintenance_buy"]),
            margin_rate_maintenance_sell=_f(row["margin_rate_maintenance_sell"]),
            trade_mode=int(_f(row["SYMBOL_TRADE_MODE"])),
            trade_sessions=trade_sessions, sessions_known=bool(wk),
            commission=comm.get(name, Commission("unknown", 0.0, False, "", "symbol not in commission table")),
        )
    return out


def load_spec(export_small_dir, symbol, **kw) -> SymbolSpec:
    return load_specs(export_small_dir, symbols=[symbol], **kw)[symbol]
