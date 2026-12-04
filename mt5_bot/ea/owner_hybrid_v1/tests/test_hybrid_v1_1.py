# -*- coding: utf-8 -*-
"""Static checks of the owner's private Robertino_Hybrid_v1_1.mq5. There is no MQL5 compiler here: these tests
catch only what a text scan can catch. They do NOT prove that the file compiles. The private files are outside
the repository; every test skips when the file is absent."""
import datetime as dt
import hashlib
import math
import os
import re
from zoneinfo import ZoneInfo

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PRIV = "/home/user/owner_private/ea"
NEW = os.path.join(PRIV, "Robertino_Hybrid_v1_1.mq5")
ORIG = os.path.join(PRIV, "Robertino_Hybrid_v1.mq5")
DOCS = os.path.join(HERE, "mql5_doc_functions_hybrid.txt")

pytestmark = pytest.mark.skipif(not (os.path.exists(NEW) and os.path.exists(ORIG)),
                                reason="private EA files not present")


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def strip(src):
    """Remove comments and string literals (strings become empty strings)."""
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r'"(\\.|[^"\\])*"', '""', src)
    src = re.sub(r"//[^\n]*", "", src)
    return src


def functions(code):
    """Top-level (header, body) pairs of a comment-stripped source."""
    out, depth, start, hdr_start, i = [], 0, 0, 0, 0
    for i, ch in enumerate(code):
        if ch == "{":
            if depth == 0:
                hdr, start = code[hdr_start:i], i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                out.append((hdr.strip(), code[start:i + 1]))
                hdr_start = i + 1
        elif ch == ";" and depth == 0:
            hdr_start = i + 1
    return out


def body_of(code, name):
    for hdr, body in functions(code):
        if re.search(r"\b" + re.escape(name) + r"\s*\(", hdr):
            return body
    raise AssertionError("function not found: " + name)


NEWSRC = read(NEW) if os.path.exists(NEW) else ""
ORIGSRC = read(ORIG) if os.path.exists(ORIG) else ""
CODE = strip(NEWSRC)


def test_original_untouched_and_version():
    assert hashlib.sha256(open(ORIG, "rb").read()).hexdigest().startswith("bf3cdf354bbc6660")
    assert re.search(r'^#property version\s+"1\.10"\s*$', NEWSRC, re.M)
    assert NEWSRC.count("// v1.1:") >= 25


def test_brackets_balanced():
    for a, b in ("{}", "()", "[]"):
        assert CODE.count(a) == CODE.count(b), a
    depth = 0
    for ch in CODE:
        depth += (ch == "{") - (ch == "}")
        assert depth >= 0
    assert depth == 0


def test_original_inputs_kept_and_new_inputs():
    new_lines = set(l.rstrip() for l in NEWSRC.splitlines())
    n = 0
    for l in ORIGSRC.splitlines():
        if l.startswith("input "):
            n += 1
            assert l.rstrip() in new_lines, l
    assert n == 26
    want = {"InpAllowRealAccount": "false", "InpUS30TriggerBars": "2", "InpMaxAccountHeatPct": "4.00",
            "InpPyramidNeedsH4Break": "true", "InpPyramidBreakBars": "10", "InpPyramidUseInitialRisk": "true",
            "InpTimeExitTradingDays": "false"}
    for name, val in want.items():
        m = re.search(r"^input\s+\w+\s+" + name + r"\s*=\s*([^;]+);", NEWSRC, re.M)
        assert m and m.group(1).strip() == val, name
    assert 'input group "=== 6. SETUP ALIGNMENT (v1.1) ==="' in NEWSRC
    # InpAllowRealAccount sits in group 1
    g1 = NEWSRC.index('input group "=== 1.')
    g2 = NEWSRC.index('input group "=== 2.')
    assert g1 < NEWSRC.index("InpAllowRealAccount") < g2


def test_timegmt_only_in_nowutc_and_forbidden_calls():
    assert CODE.count("TimeGMT(") == 1
    assert "TimeGMT(" in body_of(CODE, "NowUtc")
    for bad in ("WebRequest", "#import", "FileWrite", "FileDelete", "FileMove", "FileCopy", "ShellExecute",
                "SendFTP", "SendMail", "SendNotification"):
        assert bad not in CODE, bad
    assert CODE.count("FileOpen(") == 1
    assert "FileOpen(" in body_of(CODE, "LoadRegimeFile")


def test_pending_orders_use_return_filling():
    n = 0
    for hdr, body in functions(CODE):
        for m in re.finditer(r"g_trade\.(BuyLimit|SellLimit)\(", body):
            n += 1
            before = body[:m.start()]
            assert "g_trade.SetTypeFilling(ORDER_FILLING_RETURN)" in before, hdr
            # the nearest SetTypeFilling before the order is the RETURN one
            last = [x for x in re.finditer(r"SetTypeFilling\w*\(([^)]*)\)", before)][-1]
            assert last.group(1) == "ORDER_FILLING_RETURN"
    assert n == 4


def test_every_trade_call_goes_through_checked_wrappers():
    for call, wrapper in (("PositionClose", "ClosePositionChecked"), ("PositionModify", "ModifyPositionChecked"),
                          ("OrderDelete", "DeleteOrderChecked")):
        for hdr, body in functions(CODE):
            if "g_trade." + call + "(" in body:
                assert wrapper in hdr, (call, hdr)
    close = body_of(CODE, "ClosePositionChecked")
    assert close.index("SetTypeFillingBySymbol(sym)") < close.index("g_trade.PositionClose(")
    for name in ("BuyLimit", "SellLimit"):
        assert len(re.findall(r"g_trade\.%s\(" % name, CODE)) == 2
    assert "ResultRetcode()" in body_of(CODE, "TradeResultOk")
    assert "ResultRetcodeDescription()" in body_of(CODE, "TradeResultOk")


def test_unchanged_rule_constants():
    must = [
        r"g_regime\.vixRatio <= 0\.95", r"posInRange >= 0\.65 && d1Close > d1Ema50",
        r"posInRange <= 0\.35 && d1Close < d1Ema50", r"h1High \+ 0\.05 \* d1Atr", r"h1Low - 0\.05 \* d1Atr",
        r"0\.15 \* h1Atr", r"stopDist = 1\.5 \* h4Atr", r"stopDist = 1\.75 \* h4Atr", r"0\.382 \* impulseRange",
        r"1\.20 \* medVol", r"2\.5, 240\)", r"2\.5, 360\)", r"CopyHigh\(InpSymbolXAU, PERIOD_H4, 2, 20, highs\) != 20",
        r"CopyLow\(InpSymbolXAU,\s+PERIOD_H4, 2, 20, lows\)\s+!= 20", r"GetMedianTickVolume\(InpSymbolUS30, PERIOD_H1, 2, 20\)",
        r"GetMedianTickVolume\(InpSymbolXAU, PERIOD_H4, 2, 20\)", r"dfii10Chg20d < -0\.10",
        r"cotGoldPct >= 20\.0 && g_regime\.cotGoldPct <= 85\.0", r"dfii10Chg20d >\s+0\.10",
        r"cotGoldPct >= 15\.0 && g_regime\.cotGoldPct <= 80\.0", r"bClose > donchHigh", r"bClose < donchLow",
        r"3 \* 3600", r"16 \* 3600", r"curP - openP\) >= 1\.5 \* oneR", r"openP \+ 0\.25 \* oneR",
        r"openP - curP\) >= 1\.5 \* oneR", r"openP - 0\.25 \* oneR", r"maxCashRisk \* 1\.08",
        r"PERIOD_D1, 14\)", r"PERIOD_D1, 50, 0, MODE_EMA", r"for\(int k = 1; k < 10; k\+\+\)",
        r"bdt\.hour != InpNYCashOpenHourServer",
    ]
    for pat in must:
        assert re.search(pat, CODE), pat


def test_structure_of_v11_changes():
    gov = body_of(CODE, "RunRiskGovernor")
    seg = gov[gov.index("g_dailyBreakerTripped = true"):gov.index("for(int i = PositionsTotal()")]
    assert "return" not in seg                       # A10
    assert "ProcessSleeves();" in body_of(CODE, "OnTick")
    timer = body_of(CODE, "OnTimer")
    for need in ("ProcessSleeves();", "CheckTimeStops(", "ExpireOwnPendingOrders();", "RetryFlatten();"):
        assert need in timer, need
    init = body_of(CODE, "OnInit")
    assert re.search(r"if\(MQLInfoInteger\(MQL_TESTER\)\)\s*GlobalVariablesDeleteAll\(", init)
    assert "MQL_TESTER" in init and "INIT_FAILED" in init and "InpAllowRealAccount" in init
    assert "ACCOUNT_TRADE_MODE_REAL" in init
    for v in ("g_lastUS30_H1", "g_lastUS30_H4", "g_lastXAU_H4", "g_lastXAU_D1"):
        assert re.search(v + r"\s*=\s*iTime\(", init), v   # A7
    assert "firstSeen" in body_of(CODE, "ProcessSleeves")
    # B1 / B2 / B3 / B4 / B5 switches present
    assert "h1BarsElapsed >= InpUS30TriggerBars" in body_of(CODE, "EvaluateUS30CompletedH1")
    assert "InpMaxAccountHeatPct" in body_of(CODE, "HeatBlocks")
    insp = body_of(CODE, "InspectSleevePositions")
    assert "InpPyramidNeedsH4Break" in insp and "InpPyramidUseInitialRisk" in insp
    assert "InpTimeExitTradingDays" in body_of(CODE, "TimeStopDue")
    assert "SYMBOL_EXPIRATION_SPECIFIED" in body_of(CODE, "SymbolAllowsSpecifiedExpiry")
    assert "SYMBOL_TRADE_FREEZE_LEVEL" in body_of(CODE, "PendingPricesOk")
    # A6: all names prefixed RH_
    for name in re.findall(r'(?:GlobalVariable(?:Set|Get|Check|Del))\("([^"]*)"', NEWSRC):
        assert name.startswith("RH_"), name
    # A11: no handle creation per call outside OnInit and the cache
    assert "IndicatorRelease(h);" not in body_of(CODE, "GetDynamicDailyATR")


# ---------------------------------------------------------------- DST mirror (line for line)
def cmod(a, b):
    """MQL5 (C) integer remainder: sign follows the dividend."""
    return a - b * int(a / b)


def mql_dow(d):
    return (d.weekday() + 1) % 7          # Sunday = 0, as MqlDateTime.day_of_week


def is_us_dst_ny_wall(t):
    """Mirror of IsUsDstNyWall in the MQL5 file. t: naive datetime holding the New York wall clock."""
    t_mon, t_day, t_hour, t_dow = t.month, t.day, t.hour, mql_dow(t)
    if t_mon < 3 or t_mon > 11:
        return False
    if t_mon > 3 and t_mon < 11:
        return True
    dow1 = cmod(cmod(t_dow - (t_day - 1), 7) + 7, 7)
    firstSun = 1 + cmod(7 - dow1, 7)
    if t_mon == 3:
        secondSun = firstSun + 7
        if t_day > secondSun:
            return True
        if t_day < secondSun:
            return False
        return t_hour >= 2
    if t_day < firstSun:
        return True
    if t_day > firstSun:
        return False
    return t_hour < 2


def now_utc_tester(server):
    """Mirror of the tester branch of NowUtc: server = New York + 7 h."""
    if is_us_dst_ny_wall(server - dt.timedelta(hours=7)):
        return server - dt.timedelta(hours=3)
    return server - dt.timedelta(hours=2)


def test_mql_function_text_matches_mirror():
    body = body_of(CODE, "IsUsDstNyWall")
    for frag in ("t.mon < 3 || t.mon > 11", "t.mon > 3 && t.mon < 11",
                 "int dow1     = ((t.day_of_week - (t.day - 1)) % 7 + 7) % 7;",
                 "int firstSun = 1 + (7 - dow1) % 7;", "int secondSun = firstSun + 7;", "return (t.hour >= 2);",
                 "return (t.hour < 2);"):
        assert re.sub(r"\s+", " ", frag) in re.sub(r"\s+", " ", NEWSRC[NEWSRC.index("bool IsUsDstNyWall"):]), frag
    nw = body_of(CODE, "NowUtc")
    assert "IsUsDstNyWall(srv - 7 * 3600)" in nw and "srv - 3 * 3600" in nw and "srv - 2 * 3600" in nw
    assert body  # found


def test_dst_mirror_vs_zoneinfo_every_hour_2015_2026():
    ny = ZoneInfo("America/New_York")
    utc = ZoneInfo("UTC")
    t = dt.datetime(2015, 1, 1)
    end = dt.datetime(2027, 1, 1)
    checked = 0
    while t < end:
        aware = t.replace(tzinfo=ny)                       # fold = 0
        back = aware.astimezone(utc).astimezone(ny).replace(tzinfo=None)
        if back == t:                                      # skip the non-existent hour of spring-forward
            assert is_us_dst_ny_wall(t) == bool(aware.dst()), t
            checked += 1
        t += dt.timedelta(hours=1)
    assert checked > 12 * 8700


def test_now_utc_tester_recovers_utc_every_hour_2015_2026():
    ny = ZoneInfo("America/New_York")
    u = dt.datetime(2015, 1, 1, tzinfo=dt.timezone.utc)
    end = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)
    n = 0
    while u < end:
        wall = u.astimezone(ny)
        if wall.fold == 0:      # the second pass of the repeated November hour cannot be told apart by wall clock
            server = wall.replace(tzinfo=None) + dt.timedelta(hours=7)
            assert now_utc_tester(server) == u.replace(tzinfo=None), u
            n += 1
        u += dt.timedelta(hours=1)
    assert n > 12 * 8700


def test_known_switch_instants():
    f = lambda y, m, d, h: is_us_dst_ny_wall(dt.datetime(y, m, d, h))
    assert not f(2026, 3, 8, 1) and f(2026, 3, 8, 3) and not f(2026, 3, 7, 23)
    assert f(2026, 11, 1, 1) and not f(2026, 11, 1, 2) and f(2026, 10, 31, 23)


# ---------------------------------------------------------------- documentation list
def test_new_library_functions_are_documented():
    kw = {"if", "for", "while", "return", "int", "double", "bool", "string", "datetime", "long", "ulong", "uint",
          "void", "switch", "sizeof"}
    code, ocode = CODE, strip(ORIGSRC)
    own = set()
    for hdr, _ in functions(code):
        m = re.search(r"(\w+)\s*\([^)]*\)\s*$", hdr)
        if m:
            own.add(m.group(1))

    def calls(s):
        c = set(re.findall(r"(?<![\w.])([A-Za-z_]\w*)\s*\(", s))
        c |= set("." + m for m in re.findall(r"\.([A-Za-z_]\w*)\s*\(", s))
        return c
    new = sorted(x for x in calls(code) - calls(ocode) if x not in own and x not in kw)
    listed = {}
    for l in read(DOCS).splitlines():
        if l.strip() and not l.startswith("#"):
            name, url = l.split("\t")
            assert url.startswith("https://www.mql5.com/en/docs/"), l
            listed[name.split(".")[-1]] = url
    for n in new:
        assert n.lstrip(".") in listed, n
    assert len(new) >= 15
