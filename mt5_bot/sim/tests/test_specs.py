"""Tests for sim/specs.py: export reading, trade sessions, swap, commission rules.
Fixtures are tiny hand-written TSVs; the realdata tests read the real export if present."""
import math
from pathlib import Path

import pytest

from sim import specs

EXPORT_SMALL = Path("/home/user/robertino-mt5-data/mt5bot_export/small")

STATIC_COLS = ["name", "file_name", "SYMBOL_DIGITS", "SYMBOL_TRADE_CALC_MODE", "SYMBOL_TRADE_MODE", "SYMBOL_SWAP_MODE",
               "SYMBOL_SWAP_ROLLOVER3DAYS", "SYMBOL_POINT", "SYMBOL_TRADE_TICK_SIZE", "SYMBOL_TRADE_CONTRACT_SIZE",
               "SYMBOL_VOLUME_MIN", "SYMBOL_VOLUME_MAX", "SYMBOL_VOLUME_STEP", "SYMBOL_SWAP_LONG", "SYMBOL_SWAP_SHORT",
               "SYMBOL_SWAP_SUNDAY", "SYMBOL_SWAP_MONDAY", "SYMBOL_SWAP_TUESDAY", "SYMBOL_SWAP_WEDNESDAY",
               "SYMBOL_SWAP_THURSDAY", "SYMBOL_SWAP_FRIDAY", "SYMBOL_SWAP_SATURDAY", "SYMBOL_CURRENCY_BASE",
               "SYMBOL_CURRENCY_PROFIT", "SYMBOL_CURRENCY_MARGIN", "margin_rate_initial_buy",
               "margin_rate_maintenance_buy", "margin_rate_initial_sell", "margin_rate_maintenance_sell"]


def _row(**kw):
    base = dict(file_name="", SYMBOL_DIGITS="5", SYMBOL_TRADE_CALC_MODE="5", SYMBOL_TRADE_MODE="4",
                SYMBOL_SWAP_MODE="1", SYMBOL_SWAP_ROLLOVER3DAYS="3", SYMBOL_POINT="0.00001",
                SYMBOL_TRADE_TICK_SIZE="0.00001", SYMBOL_TRADE_CONTRACT_SIZE="100000",
                SYMBOL_VOLUME_MIN="0.01", SYMBOL_VOLUME_MAX="100", SYMBOL_VOLUME_STEP="0.01",
                SYMBOL_SWAP_LONG="-7.08", SYMBOL_SWAP_SHORT="1.42", SYMBOL_SWAP_SUNDAY="0",
                SYMBOL_SWAP_MONDAY="1", SYMBOL_SWAP_TUESDAY="1", SYMBOL_SWAP_WEDNESDAY="3",
                SYMBOL_SWAP_THURSDAY="1", SYMBOL_SWAP_FRIDAY="1", SYMBOL_SWAP_SATURDAY="0",
                SYMBOL_CURRENCY_BASE="EUR", SYMBOL_CURRENCY_PROFIT="USD", SYMBOL_CURRENCY_MARGIN="EUR",
                margin_rate_initial_buy="0.0334", margin_rate_maintenance_buy="0",
                margin_rate_initial_sell="0.0334", margin_rate_maintenance_sell="0")
    base.update(kw)
    return [base[c] for c in STATIC_COLS]


@pytest.fixture
def export(tmp_path):
    rows = [_row(name="EURUSD"),
            _row(name="NOSESS"),
            _row(name="WEIRD", SYMBOL_SWAP_MODE="2")]
    (tmp_path / "symbols_static.tsv").write_text(
        "\t".join(STATIC_COLS) + "\n" + "\n".join("\t".join(r) for r in rows) + "\n")
    ses = ["symbol\tkind\tday_of_week\tsession_index\tfrom_seconds\tto_seconds"]
    for dow in range(1, 6):
        to = 86100 if dow == 5 else 86340
        ses.append("EURUSD\tquote\t%d\t0\t60\t%d" % (dow, to))
        ses.append("EURUSD\ttrade\t%d\t0\t60\t%d" % (dow, to))
    (tmp_path / "sessions.tsv").write_text("\n".join(ses) + "\n")
    comm = ("symbol,round_trip_commission_points,asset_class,sub_class,basis\n"
            "EURUSD,7.0,Forex,Majors,published: 3.50 USD per lot per side\n")
    (tmp_path / "comm.csv").write_text(comm)
    return tmp_path


# 2017-01-02 is a Monday; its 00:00 is 1483315200
MON = 1483315200


def test_load_specs_fields(export):
    sp = specs.load_specs(export, commission_csv=export / "comm.csv", measured_csv=export / "nomeasured.csv")
    e = sp["EURUSD"]
    assert (e.contract_size, e.point, e.digits, e.tick_size) == (100000.0, 1e-5, 5, 1e-5)
    assert (e.volume_min, e.volume_step, e.volume_max) == (0.01, 0.01, 100.0)
    assert (e.currency_base, e.currency_profit, e.currency_margin) == ("EUR", "USD", "EUR")
    assert (e.calc_mode, e.swap_mode, e.swap_long, e.swap_short) == (5, 1, -7.08, 1.42)
    assert e.swap_ratios == (0.0, 1.0, 1.0, 3.0, 1.0, 1.0, 0.0)           # Sunday .. Saturday, triple Wednesday
    assert e.margin_rate_initial_buy == 0.0334
    assert e.trade_sessions[1] == ((60, 86340),) and e.trade_sessions[5] == ((60, 86100),)
    assert e.trade_sessions[0] == () and e.trade_sessions[6] == ()
    assert e.sessions_known
    assert e.commission.kind == "per_lot_side" and e.commission.amount == 3.5 and e.commission_established
    assert e.commission.source == "published"
    assert not sp["NOSESS"].sessions_known
    assert specs.load_spec(export, "EURUSD", commission_csv=export / "comm.csv").name == "EURUSD"
    with pytest.raises(KeyError):
        specs.load_specs(export, symbols=["NOPE"])


def test_unknown_commission_flag(export):
    sp = specs.load_specs(export, commission_csv=export / "comm.csv", measured_csv=export / "nomeasured.csv")
    c = sp["NOSESS"].commission
    assert c.kind == "unknown" and not c.established and not sp["NOSESS"].commission_established
    assert c.per_side(5, 100000, 1.1) == 0.0


def test_measured_overrides_published(export):
    m = export / "measured.csv"
    m.write_text("symbol,round_trip_commission_account_ccy_per_lot,round_trip_commission_points\nEURUSD,7.0,7.0\n")
    e = specs.load_specs(export, commission_csv=export / "comm.csv", measured_csv=m)["EURUSD"]
    assert e.commission.source == "measured" and e.commission.amount == 3.5 and e.commission.established


def test_parse_commission_rules():
    f = specs.parse_commission_basis
    c = f("published: 3.50 USD per lot per side", 7.0)
    assert (c.kind, c.amount, c.established) == ("per_lot_side", 3.5, True)
    assert c.per_side(2.0, 100000, 1.1) == 7.0                       # 2 lots x 3.50
    c = f("published: 0.02 USD per share per side", 1.0)
    assert (c.kind, c.amount) == ("per_share_side", 0.02)
    assert c.per_side(100, 1.0, 150.0) == pytest.approx(2.0)          # 100 shares x 0.02
    c = f("published: 0.10% per side, at last development close", 5.0)
    assert (c.kind, c.amount) == ("pct_value_side", 0.10)
    # 100 shares at 50 GBP = 5000 GBP, 0.10% = 5 GBP, x1.25 USD per GBP = 6.25
    assert c.per_side(100, 1.0, 50.0, 1.25) == pytest.approx(6.25)
    c = f("published: 0.07% per side, at last development close")
    assert c.kind == "pct_value_side" and c.amount == 0.07
    c = f("published: spread-only market", 0.0)
    assert c.kind == "none" and c.established and c.per_side(3, 100, 10) == 0.0
    for b in ("not set", "not set: rate for this market not established", "", None):
        c = f(b)
        assert c.kind == "unknown" and not c.established


def test_is_trade_open_and_next_open(export):
    e = specs.load_specs(export, commission_csv=export / "comm.csv", measured_csv=export / "nomeasured.csv")["EURUSD"]
    assert not specs.is_trade_open(e, MON)                    # 00:00:00 Monday: before 00:01
    assert not specs.is_trade_open(e, MON + 59)
    assert specs.is_trade_open(e, MON + 60)                   # 00:01:00 first second open
    assert specs.is_trade_open(e, MON + 86339)                # 23:58:59 open
    assert not specs.is_trade_open(e, MON + 86340)            # 23:59:00 closed
    assert specs.is_trade_open(e, MON + 4 * 86400 + 86099)    # Friday 23:54:59 open
    assert not specs.is_trade_open(e, MON + 4 * 86400 + 86100)    # Friday 23:55 closed
    assert not specs.is_trade_open(e, MON + 5 * 86400 + 43200)    # Saturday noon
    assert not specs.is_trade_open(e, MON - 86400 + 43200)        # Sunday noon
    assert e.is_trade_open(MON + 3600)
    # next open
    assert specs.next_open_time(e, MON + 3600) == MON + 3600                  # already open
    assert specs.next_open_time(e, MON + 30) == MON + 60                      # first minute
    assert specs.next_open_time(e, MON + 86340 + 10) == MON + 86400 + 60      # after 23:59 -> Tuesday 00:01
    fri_late = MON + 4 * 86400 + 86200
    assert specs.next_open_time(e, fri_late) == MON + 7 * 86400 + 60          # Friday night -> Monday 00:01
    assert specs.next_open_time(e, MON + 5 * 86400) == MON + 7 * 86400 + 60   # Saturday -> Monday
    # a symbol without session rows is always open
    ns = specs.load_specs(export, commission_csv=export / "comm.csv")["NOSESS"]
    assert specs.is_trade_open(ns, MON) and specs.next_open_time(ns, MON) == MON


def test_swap_modes(export):
    sp = specs.load_specs(export, commission_csv=export / "comm.csv")
    e = sp["EURUSD"]
    # points: ratio x swap points x point x contract x lots = 1 x 1.42 x 1e-5 x 1e5 x 1 = 1.42 (short, Monday)
    assert specs.swap_amount(e, -1, 1.0, 1.0, 1.1) == pytest.approx(1.42)
    # long, Wednesday triple: 3 x -7.08 x 1 x 2 lots = -42.48
    assert specs.swap_amount(e, 1, 2.0, 3.0, 1.1) == pytest.approx(-42.48)
    # conversion to account currency
    assert specs.swap_amount(e, 1, 1.0, 1.0, 1.1, conv=0.5) == pytest.approx(-3.54)
    assert specs.swap_amount(e, 1, 1.0, 0.0, 1.1) == 0.0                     # Saturday ratio 0
    # percent modes: annual percent of value / 360 per weighted night
    pct5 = e.__class__(**{**e.__dict__, "swap_mode": 5, "swap_long": -7.3, "swap_short": 2.3, "contract_size": 1.0})
    # long 2 shares at current price 100: 1 x -7.3/100/360 x 2 x 1 x 100 = -0.0405555...
    assert specs.swap_amount(pct5, 1, 2.0, 1.0, 100.0, open_price=80.0) == pytest.approx(-7.3 / 100 / 360 * 200)
    pct6 = e.__class__(**{**pct5.__dict__, "swap_mode": 6})
    assert specs.swap_amount(pct6, 1, 2.0, 1.0, 100.0, open_price=80.0) == pytest.approx(-7.3 / 100 / 360 * 160)
    assert specs.swap_amount(pct5, -1, 2.0, 3.0, 100.0) == pytest.approx(3 * 2.3 / 100 / 360 * 200)
    none = e.__class__(**{**e.__dict__, "swap_mode": 0})
    assert specs.swap_amount(none, 1, 1.0, 3.0, 1.1) == 0.0
    weird = sp["WEIRD"]
    with pytest.raises(NotImplementedError, match="swap mode 2"):
        specs.swap_amount(weird, 1, 1.0, 1.0, 1.1)


@pytest.mark.realdata
@pytest.mark.skipif(not (EXPORT_SMALL / "symbols_static.tsv").exists(), reason="export not present")
def test_real_export_eurusd_and_rules():
    sp = specs.load_specs(EXPORT_SMALL, symbols=["EURUSD", "AAPL.US", "VOD.GB", "GER40", "0001.HK"])
    e = sp["EURUSD"]
    assert e.contract_size == 100000 and e.swap_ratios == (0, 1, 1, 3, 1, 1, 0)
    assert e.trade_sessions[1] == ((60, 86340),) and e.trade_sessions[5] == ((60, 86100),)
    assert e.commission.amount == 3.5 and e.commission.source == "measured"
    assert sp["AAPL.US"].commission.kind == "per_share_side" and sp["AAPL.US"].commission.amount == 0.02
    assert sp["VOD.GB"].commission.kind == "pct_value_side" and sp["VOD.GB"].commission.amount == 0.10
    assert sp["GER40"].commission.kind == "none"
    assert not sp["0001.HK"].commission_established
