# -*- coding: utf-8 -*-
"""PROG-3 choice and verdict rules (research/p3_exact_audit/prog3.py) on made-up rows; no market data."""
import numpy as np
import pandas as pd

from research.p3_exact_audit import prog3 as P


def rows(data):
    return pd.DataFrame(data, columns=["name", "role", "tf", "z1_n", "z1_mean", "z1_t"])


def test_choice_takes_the_best_eligible_zone1_score_and_skips_thin_or_losing_candidates():
    r = rows([("G1", "candidate", "H1", 300, 0.05, 1.0), ("G2", "candidate", "H1", 59, 0.30, 3.0),
              ("G3", "candidate", "H1", 200, -0.01, 2.5), ("G4", "candidate", "H4", 100, 0.10, 1.5)])
    ch = P.choose(r, "GOLD1-XAUUSD")
    assert ch["chosen"] == "G4" and ch["eligible"] == ["G1", "G4"]
    assert "59 < 60" in ch["reasons"]["G2"] and "not above 0" in ch["reasons"]["G3"]


def test_daily_candidates_need_30_zone1_trades_and_ties_keep_list_order():
    r = rows([("K1", "candidate", "D1", 29, 0.2, 2.0), ("K2", "candidate", "D1", 30, 0.2, 1.2), ("K4", "candidate", "D1", 40, 0.1, 1.2)])
    ch = P.choose(r, "COCOA1-D1")
    assert ch["chosen"] == "K2"


def test_dev3_candidate_must_beat_the_control_score_and_no_choice_is_possible():
    r = rows([("C0", "control", "H1", 2000, 0.05, 1.8), ("F1", "candidate", "H1", 900, 0.1, 1.7), ("F2", "candidate", "H1", 900, 0.1, 1.9)])
    assert P.choose(r, "DEV3-USDJPY-H1")["chosen"] == "F2"
    r2 = rows([("C0", "control", "H1", 2000, 0.05, 2.5), ("F1", "candidate", "H1", 900, 0.1, 1.7)])
    ch = P.choose(r2, "DEV3-USDJPY-H1")
    assert ch["chosen"] is None and "not above V2" in ch["reasons"]["F1"]


def test_verdict_lines():
    ev = {"E1_p": 0.01, "E2_mean": 0.2, "E2_t": 2.1, "P1_pass": True, "P2_pass": True, "P4_pass": True, "P5_p": 0.01}
    v = P.verdict(ev, "GOLD1-XAUUSD")
    assert v["beats_random_entries"] and v["proven_on_validation"]
    v = P.verdict(dict(ev, E1_p=0.02), "GOLD1-XAUUSD")            # 0.02 > 0.05/3
    assert not v["E1"] and not v["beats_random_entries"]
    v = P.verdict(dict(ev, E2_t=1.99, P1_pass=False), "GOLD1-XAUUSD")
    assert not v["E2"] and not v["proven_on_validation"]
    v = P.verdict(dict(ev, P5_p=None), "COCOA1-D1")
    assert v["beats_random_entries"] and not v["proven_on_validation"]
    d = dict(ev, pf=1.5, ret_dd=2.0, v2_pf=1.6, v2_ret_dd=1.0)
    assert not P.verdict(d, "DEV3-USDJPY-H1")["replaces_v2"]
    assert P.verdict(dict(d, pf=1.6), "DEV3-USDJPY-H1")["replaces_v2"]


def test_zone_stats_counts_only_the_asked_zones():
    te = np.array([0, 86400 * 7, 86400 * 14, 86400 * 21], np.int64)
    net = np.array([1.0, -0.5, 2.0, 0.5])
    zone = np.array([1, 2, 3, 3])
    s = P.zone_stats(te, net, zone, [2, 3])
    assert s["n"] == 3 and abs(s["mean"] - 2.0 / 3) < 1e-12 and abs(s["sum"] - 2.0) < 1e-12
    assert P.zone_stats(te, net, zone, [4])["n"] == 0


def test_twin_subset():
    tw = {"sig_i": [1, 5, 9], "t_entry": [10, 50, 90], "t_exit": [20, 60, 95], "r": [0.5, -1.0, 0.25]}
    assert P.twin_subset({"sig_i": [5], "t_entry": [50], "t_exit": [60], "r": [-1.0]}, tw)
    assert not P.twin_subset({"sig_i": [5], "t_entry": [50], "t_exit": [70], "r": [-1.0]}, tw)      # held longer than the twin = the PROG-3 fault
    assert P.twin_subset({"sig_i": [], "t_entry": [], "t_exit": [], "r": []}, tw)
