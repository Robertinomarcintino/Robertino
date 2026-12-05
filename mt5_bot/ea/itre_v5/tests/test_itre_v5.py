# -*- coding: utf-8 -*-
"""Static checks of the owner's private ITRE_v5.mq5 and ITRE_v5_CalendarExport.mq5. There is no MQL5 compiler
here: these tests catch only what a text scan can catch. They do NOT prove that the files compile. The private files
are outside the repository; every test skips when they are absent."""
import os
import re

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PRIV = "/home/user/owner_private/ea"
EA = os.path.join(PRIV, "ITRE_v5.mq5")
SCRIPT = os.path.join(PRIV, "ITRE_v5_CalendarExport.mq5")
DOCS = os.path.join(HERE, "mql5_doc_functions_itre.txt")

pytestmark = pytest.mark.skipif(not (os.path.exists(EA) and os.path.exists(SCRIPT)),
                                reason="private EA files not present")


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def strip(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r'"(\\.|[^"\\])*"', '""', src)
    src = re.sub(r"'(\\.|[^'\\])'", "' '", src)
    src = re.sub(r"//[^\n]*", "", src)
    return src


def functions(code):
    out, depth, start, hdr_start = [], 0, 0, 0
    hdr = ""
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
        if re.search(r"\b" + re.escape(name) + r"\s*\(", hdr) and not hdr.startswith(("struct", "enum")):
            return body
    raise AssertionError("function not found: " + name)


SRC = read(EA) if os.path.exists(EA) else ""
SSRC = read(SCRIPT) if os.path.exists(SCRIPT) else ""
CODE = strip(SRC)
SCODE = strip(SSRC)


def inputs(src):
    d = {}
    for m in re.finditer(r"^input\s+(?:group\s+)?(\w+)\s+(\w+)\s*=\s*([^;]+);", src, re.M):
        d[m.group(2)] = m.group(3).strip().strip('"')
    return d


INP = inputs(SRC)


# ------------------------------------------------------------------ structure
def test_brackets_balanced():
    for c in (CODE, SCODE):
        for a, b in ("{}", "()", "[]"):
            assert c.count(a) == c.count(b), a
        depth = 0
        for ch in c:
            depth += (ch == "{") - (ch == "}")
            assert depth >= 0
        assert depth == 0
        paren = 0
        for ch in c:
            paren += (ch == "(") - (ch == ")")
            assert paren >= 0
        assert paren == 0


def test_required_event_handlers_defined_once():
    for name in ("OnInit", "OnDeinit", "OnTick", "OnTradeTransaction"):
        assert len(re.findall(r"^\w+\s+" + name + r"\s*\(", CODE, re.M)) == 1, name
    assert len(re.findall(r"^void\s+OnStart\s*\(", SCODE, re.M)) == 1


def test_no_function_defined_twice():
    names = []
    for hdr, _ in functions(CODE):
        if hdr.startswith(("struct", "enum")):
            continue
        m = re.search(r"(\w+)\s*\([^)]*\)\s*$", hdr)
        if m:
            names.append(m.group(1))
    dup = sorted(set(n for n in names if names.count(n) > 1))
    assert not dup, dup
    assert len(names) > 60


def test_enums_declared_before_inputs_that_use_them():
    for enum_name in ("ENUM_ITRE_PRESET", "ENUM_ITRE_SCOPE"):
        assert SRC.index("enum " + enum_name) < SRC.index("input " + enum_name)


def test_identifiers_are_declared():
    declared = set(INP)
    declared |= set(re.findall(r"^#define\s+(\w+)", CODE, re.M))
    for m in re.finditer(r"enum\s+\w+\s*\{(.*?)\}", CODE, re.S):
        declared |= set(re.findall(r"\b([A-Z][A-Z0-9_]+)\b", m.group(1)))
    for m in re.finditer(r"^(?:[A-Za-z_]\w*)\s+((?:\*|&)?\w+(?:\[[^\]]*\])?(?:\s*=\s*[^;,]+)?(?:\s*,\s*\w+(?:\[[^\]]*\])?(?:\s*=\s*[^;,]+)?)*)\s*;",
                         CODE, re.M):
        for part in m.group(1).split(","):
            nm = re.match(r"\s*(\w+)", part)
            if nm:
                declared.add(nm.group(1))
    declared |= set(re.findall(r"^\w+\s+(\w+)\[\]\s*=", CODE, re.M))
    used = set(re.findall(r"\b(g_\w+|h_\w+|Inp\w+|G_[A-Z0-9_]+|Q_[A-Z_]+|W_[A-Z0-9_]+|TRAP_[A-Z]+|ITRE_\w+)\b", CODE))
    missing = sorted(u for u in used if u not in declared)
    assert not missing, missing


# ------------------------------------------------------------------ rulebook numbers
EXPECT = {
    # section 2.2 / presets are checked below; Step 0
    "InpMaxDDPct": "8.5", "InpThrottleDDPct": "5.0", "InpRiskPct": "0.50", "InpThrottleRiskPct": "0.25",
    "InpDailyLossPct": "2.0", "InpMaxConsecLosses": "2", "InpResumeTime": "00:05",
    "InpFridayEodTime": "21:45", "InpBlackoutStart": "23:45", "InpBlackoutEnd": "01:15",
    "InpNewsBeforeMin": "30", "InpNewsAfterMin": "20", "InpMondayStart": "10:00", "InpFridayEnd": "17:30",
    "InpSpreadAtrFrac": "0.10",
    # Step 1
    "InpH4EmaPeriod": "50", "InpH1EmaFastPeriod": "50", "InpH1EmaSlowPeriod": "200", "InpH1SlowCompareShift": "5",
    "InpAdxPeriod": "14", "InpAdxMin": "18.0",
    # Step 2
    "InpAtrPeriod": "14", "InpPoolScanBars": "40", "InpFractalKMin": "3", "InpFractalKMax": "38", "InpOppBars": "24",
    # Step 3
    "InpVolSmaFrom": "3", "InpVolSmaTo": "22", "InpDepthMinAtr": "0.12", "InpDepthMaxAtr": "0.85",
    "InpVolMult": "1.30", "InpArmMinutes": "15", "InpInvalM1Atr": "0.05", "InpInvalM5Atr": "0.25",
    # Step 4
    "InpMssLowBars": "10", "InpMssLhBars": "5", "InpBodyFrac": "0.55", "InpCaseAMaxAtr": "0.75",
    "InpCaseBMaxAtr": "1.35", "InpLimitFvgFrac": "0.50", "InpLimitExpiryMin": "8", "InpDeviationPoints": "15",
    # Step 5
    "InpSlAtrPad": "0.15", "InpClampMinAtr": "0.30", "InpClampPadAtr": "0.35", "InpClampMaxAtr": "1.40",
    "InpTpR": "4.5", "InpStage1R": "1.5", "InpStage1Frac": "0.40", "InpBeBufferR": "0.15", "InpStage2R": "3.0",
    "InpStage2OppMinR": "2.2", "InpStage2Frac": "0.40", "InpRunnerStartR": "2.0", "InpTrailFractalAtr": "0.20",
    "InpTrailChandAtr": "1.2", "InpTrailChandBars": "4", "InpTrailMinPoints": "2", "InpStagnationMinutes": "40",
    "InpStagnationMaxR": "0.50",
    # switches asked of the owner (Q1..Q3) and safety defaults
    "InpKZ2BoxMode": "ITRE_KZ2BOX_SESSION_BEFORE", "InpAllowMultiBarImpulse": "true", "InpImpulseBars": "3",
    "InpStagnationOnce": "false", "InpAllowRealAccount": "false",
    "InpReleaseLock": "false", "InpTesterRunWithoutNewsFile": "false", "InpRequireHedging": "true",
    "InpNewsFile": "itre_calendar.csv",
}


def test_every_default_equals_the_rulebook():
    for name, val in EXPECT.items():
        assert name in INP, name
        assert INP[name] == val, (name, INP[name], val)


def test_custom_preset_defaults_are_preset_a():
    want = {"InpC_KZ1Start": "09:00", "InpC_KZ1End": "12:30", "InpC_KZ2Start": "14:30", "InpC_KZ2End": "18:00",
            "InpC_BoxStart": "01:05", "InpC_BoxEnd": "08:59", "InpC_MaxSpread": "0.28", "InpC_MinAtr": "2.20",
            "InpC_EodTime": "22:45"}
    for k, v in want.items():
        assert INP[k] == v, k


def preset_block(label):
    body = body_of(SRC, "LoadPreset")
    # the body is read from the source with comments; strings are needed here
    m = re.search(label + r"\)\s*\{(.*?)\}", body, re.S)
    assert m, label
    return m.group(1)


def test_presets_table_2_2_values():
    src_body = SRC[SRC.index("bool LoadPreset()"):]
    a = src_body[src_body.index("ITRE_PRESET_XAUUSD"):src_body.index("else if(InpPreset == ITRE_PRESET_JPN225)")]
    b = src_body[src_body.index("ITRE_PRESET_JPN225"):src_body.index("else\n     {\n      kz1s = InpC_KZ1Start")]
    for blk, vals in ((a, ('kz1s = "09:00"', 'kz1e = "12:30"', 'kz2s = "14:30"', 'kz2e = "18:00"', 'bs = "01:05"',
                           'be = "08:59"', "g_maxSpread = 0.28", "g_minAtr = 2.20", 'eod = "22:45"', 'cur = "USD"')),
                      (b, ('kz1s = "02:00"', 'kz1e = "05:00"', 'kz2s = "16:30"', 'kz2e = "18:30"', 'bs = "19:00"',
                           'be = "01:59"', "g_maxSpread = 8.5", "g_minAtr = 85.0", 'eod = "22:45"', 'cur = "JPY,USD"'))):
        for v in vals:
            assert v in blk, v


def test_preset_must_match_chart_symbol():
    body = body_of(CODE, "SymbolMatchesPreset")
    assert "XAUUSD" in SRC[SRC.index("bool SymbolMatchesPreset"):] and "JPN225" in SRC[SRC.index("bool SymbolMatchesPreset"):]
    init = body_of(CODE, "OnInit")
    assert "SymbolMatchesPreset()" in init and "INIT_FAILED" in init
    assert body


def test_inputs_grouped_by_step_with_rulebook_wording():
    groups = re.findall(r'input group "([^"]+)"', SRC)
    assert any("STEP 0" in g for g in groups) and any("STEP 1" in g for g in groups)
    assert any("STEP 2" in g for g in groups) and any("STEP 3" in g for g in groups)
    assert any("STEP 4" in g for g in groups) and any("STEP 5" in g for g in groups)
    # every input line carries a comment
    for line in SRC.splitlines():
        if line.startswith("input ") and not line.startswith("input group"):
            assert "//" in line, line


# ------------------------------------------------------------------ laws
def test_no_hardcoded_fok_and_pending_uses_return():
    assert "ORDER_FILLING_FOK" not in CODE
    send = body_of(CODE, "SendEntry")
    assert send.index("SetTypeFillingBySymbol(g_sym)") < send.index("g_trade.Buy(")
    assert send.index("SetTypeFilling(ORDER_FILLING_RETURN)") < send.index("g_trade.BuyLimit(")
    assert "SetTypeFillingBySymbol(sym)" in body_of(CODE, "ClosePositionChecked")
    assert "SetTypeFillingBySymbol(sym)" in body_of(CODE, "ClosePartialChecked")


def test_every_entry_call_carries_a_stop():
    send = body_of(CODE, "SendEntry")
    calls = re.findall(r"g_trade\.(Buy|Sell|BuyLimit|SellLimit)\(([^;]*)\);", send)
    assert [c[0] for c in calls] == ["Buy", "Sell", "BuyLimit", "SellLimit"]
    for name, args in calls:
        assert re.search(r"\bsl\b", args), name
    assert re.search(r"if\(sl <= 0\.0\)", send)
    assert send.index("if(sl <= 0.0)") < send.index("g_trade.Buy(")
    for hdr, body in functions(CODE):
        assert "OrderSend(" not in body
        if re.search(r"g_trade\.(Buy|Sell|BuyLimit|SellLimit)\(", body):
            assert "SendEntry" in hdr


def test_trade_calls_only_inside_wrappers_and_wrappers_only_from_queue():
    wrap = {"PositionClose": "ClosePositionChecked", "PositionClosePartial": "ClosePartialChecked",
            "PositionModify": "ModifyPositionChecked", "OrderDelete": "DeleteOrderChecked"}
    for call, w in wrap.items():
        for hdr, body in functions(CODE):
            if re.search(r"g_trade\." + call + r"\(", body):
                assert w in hdr, (call, hdr)
        users = [hdr for hdr, body in functions(CODE) if re.search(r"\b" + w + r"\(", body)]
        assert all("ExecItem" in h for h in users), (w, users)
    assert "ResultRetcode()" in body_of(CODE, "TradeResultOk")


def test_retry_queue_never_drops_a_refused_call():
    for need in ("Enqueue", "ProcessQueue", "ExecItem"):
        body_of(CODE, need)
    pq = body_of(CODE, "ProcessQueue")
    assert "ExecItem(it)" in pq and "g_q[i].next" in pq and "InpRetrySeconds" in pq
    # an item is removed only when ExecItem says done
    assert re.search(r"if\(done\)", pq)
    assert "ProcessQueue(now)" in body_of(CODE, "OnTick")
    ex = body_of(CODE, "ExecItem")
    for kind in ("Q_CLOSE_ALL", "Q_CLOSE_PART", "Q_MODIFY", "Q_DELETE"):
        assert kind in ex
    # a refused stage close or modify is queued, not fired once
    mp = body_of(CODE, "ManagePosition")
    assert "Enqueue(Q_CLOSE_PART" in mp and "Enqueue(Q_MODIFY" in mp
    assert "g_trade.PositionClosePartial" not in mp and "g_trade.PositionModify" not in mp


def test_modification_never_loosens_a_stop_or_leaves_none():
    ex = body_of(CODE, "ExecItem")
    assert "it.sl > cursl + 0.5 * pt" in ex and "it.sl < cursl - 0.5 * pt" in ex
    assert "if(newsl <= 0.0) return true;" in ex


def test_no_shift_zero_signal_reads():
    # no element 0 of any copied rates array, no shift 0 in buffers or iXxx price calls
    assert not re.search(r"\b(m1|m5|r)\[0\]", CODE)
    assert not re.search(r"CopyBuffer\([^;]*,\s*0\s*,\s*0\s*,", CODE)
    assert not re.search(r"\bi(Close|Open|High|Low)\([^;)]*,\s*0\s*\)", CODE)
    buf = body_of(CODE, "Buf1")
    assert "shift < 1" in buf
    # iTime(...,0) is only used to detect a new bar in OnTick and OnInit
    for hdr, body in functions(CODE):
        if re.search(r"iTime\([^;)]*,\s*0\s*\)", body):
            assert re.search(r"\bOn(Tick|Init)\b", hdr), hdr
    # loops over bars never start at 0
    assert not re.search(r"for\(int \w+ = 0; \w+ < (n|got|need)", body_of(CODE, "FindPool"))
    for name in ("TryArm", "TryTrigger", "FindPool", "ManageOnM5", "OnNewM1", "OnNewM5"):
        assert not re.search(r"\[0\]", body_of(CODE, name)), name


def test_no_account_identity_and_no_paths():
    for bad in ("ACCOUNT_LOGIN", "ACCOUNT_NAME", "ACCOUNT_SERVER", "ACCOUNT_COMPANY", "AccountInfoString",
                "TerminalInfoString", "MQLInfoString", "TERMINAL_DATA_PATH", "TERMINAL_COMMONDATA_PATH",
                "WebRequest", "#import", "SendMail", "SendNotification", "SendFTP", "ShellExecute", "FileDelete"):
        assert bad not in CODE and bad not in SCODE, bad


def test_real_account_guard_present():
    init = body_of(CODE, "OnInit")
    assert re.search(r"!g_tester && AccountInfoInteger\(ACCOUNT_TRADE_MODE\) == ACCOUNT_TRADE_MODE_REAL && !InpAllowRealAccount", init)
    assert "INIT_FAILED" in init
    assert INP["InpAllowRealAccount"] == "false"


def test_state_persistence_is_prefixed_and_restored():
    # all global-variable access goes through the three helpers that add the symbol+magic prefix
    for hdr, body in functions(CODE):
        for fn in ("GlobalVariableSet(", "GlobalVariableGet(", "GlobalVariableCheck(", "GlobalVariableDel("):
            if fn in body:
                assert re.search(r"\b(GSet|GGet|GHas|DelPosKeys)\b", hdr), (fn, hdr)
    init = body_of(SRC, "OnInit")
    assert 'g_pfx = "I5_" + symClean + "_" + StringFormat("%I64u", g_magic) + "_"' in SRC
    for need in ("LoadTrap()", "ScanPositions()", 'GGet("PEAK"', 'GGet("LOCK"', "D_SUSP"):
        assert need in init, need
    for flag in ('"S1"', '"S2"', '"LATCH"', '"STAG"'):
        assert flag in body_of(SRC, "SavePos")


def test_every_supervisor_bulkhead_and_exit_present():
    s0 = body_of(CODE, "Step0Gate")
    for g in ("G_S0_LOCK", "G_S0_DAILY", "G_S0_EOD", "G_S0_NEWS", "G_S0_EXPOSURE", "G_S0_KILLZONE", "G_S0_WEEKDAY",
              "G_S0_SPREAD_ABS", "G_S0_SPREAD_ATR"):
        assert g in s0, g
    sup = body_of(CODE, "Supervisor")
    assert "InpMaxDDPct" in sup and "InpThrottleDDPct" in sup and "W_EOD" in sup and "NewsBlocked" in sup
    assert "InpDailyLossPct" in body_of(CODE, "ScanDaily") and "InpMaxConsecLosses" in body_of(CODE, "ScanDaily")
    # Law 6 EOD, Friday
    assert "g_fridayEodMin" in body_of(CODE, "ForceFlatNow")


def test_news_tester_file_and_live_calendar():
    init = body_of(CODE, "OnInit")
    assert "INIT_FAILED" in init and "InpTesterRunWithoutNewsFile" in init and "ITRE_v5_CalendarExport" in SRC
    assert "FILE_COMMON" in body_of(CODE, "LoadNewsFile")
    assert "CalendarValueHistory(" in body_of(CODE, "RefreshNewsLive")
    nb = body_of(CODE, "NewsBlocked")
    assert "if(!g_tester) RefreshNewsLive(now);" in nb
    assert "InpNewsBeforeMin" in nb and "InpNewsAfterMin" in nb
    # live calendar is never read per tick: refresh interval guard
    assert "InpNewsRefreshMin" in body_of(CODE, "RefreshNewsLive")


def test_performance_no_history_scan_per_tick():
    tick = body_of(CODE, "OnTick")
    for bad in ("HistorySelect", "CopyRates", "CopyBuffer", "CalendarValueHistory", "FileOpen", "iBarShift"):
        assert bad not in tick, bad
    # history scans only from ScanDaily (called on a deal event flag, once per day, and at init)
    for hdr, body in functions(CODE):
        if "HistorySelect(" in body or "HistorySelectByPosition(" in body:
            assert "ScanDaily" in hdr, hdr
    sup = body_of(CODE, "Supervisor")
    assert "if(g_dailyDirty)" in sup
    # indicator handles are created in OnInit only and released in OnDeinit
    for hdr, body in functions(CODE):
        for ind in ("iMA(", "iATR(", "iADX("):
            if ind in body:
                assert "OnInit" in hdr, hdr
    de = body_of(CODE, "OnDeinit")
    assert de.count("IndicatorRelease(") == 5


def test_journal_tags_and_gate_table():
    for tag in ("[ARMED]", "[DISARM]", "[ENTRY]", "[STAGE1]", "[STAGE2]", "[TRAIL]", "[STAGNATION]", "[EOD]",
                "[NEWS]", "[LOCK]", "[THROTTLE]", "[SKIP]", "[GATES]"):
        assert tag in SRC, tag
    enum = re.search(r"enum ENUM_GATE\s*\{(.*?)\};", SRC, re.S).group(1)
    items = [x for x in re.findall(r"\b(G_[A-Z0-9_]+)\b", enum) if x != "G_COUNT"]
    names = re.search(r"string g_gName\[\] =\s*\{(.*?)\};", SRC, re.S).group(1)
    assert len(items) == len(re.findall(r'"([^"]+)"', names))
    for w in ("S0.1_DD_LOCK", "S1_BIAS_BULL", "S1_BIAS_BEAR", "S1_BIAS_NEUTRAL", "S2_POOL_FOUND", "S3_DEPTH",
              "S3_VOLUME", "S3_RECLAIM", "S3_ARMED", "S3_EXPIRED", "S4_STRUCTURE_BREAK", "S4_BODY", "S4_FVG",
              "S4_CASE_A", "S4_CASE_B", "S4_CASE_C", "S5_CLAMP_PAD", "S5_CLAMP_ABORT", "S5_ORDER_SENT", "S5_FILLED",
              "X_STAGE1", "X_STAGE2", "X_TRAIL", "X_STAGNATION", "X_EOD", "X_LOCK", "X_SL_HIT", "X_TP_HIT"):
        assert w in names, w
    de = body_of(SRC, "OnDeinit")
    assert "[GATES]" in de


# ------------------------------------------------------------------ documentation list
KW = {"if", "for", "while", "return", "int", "double", "bool", "string", "datetime", "long", "ulong", "uint", "void",
      "switch", "sizeof", "ushort", "char", "else"}


def doc_names():
    listed = {}
    for l in read(DOCS).splitlines():
        if l.strip() and not l.startswith("#"):
            name, url = l.split("\t")
            assert url.startswith("https://www.mql5.com/en/docs/"), l
            listed[name.split(".")[-1]] = url
    return listed


def own_functions(code):
    own = set()
    for hdr, _ in functions(code):
        m = re.search(r"(\w+)\s*\([^)]*\)\s*$", hdr)
        if m:
            own.add(m.group(1))
    return own


def called(code):
    c = set(re.findall(r"(?<![\w.])([A-Za-z_]\w*)\s*\(", code))
    c |= set("." + m for m in re.findall(r"\.([A-Za-z_]\w*)\s*\(", code))
    return c


@pytest.mark.parametrize("code", [CODE, SCODE])
def test_every_function_used_is_in_the_documentation_list(code):
    listed = doc_names()
    own = own_functions(code)
    for n in sorted(called(code)):
        base = n.lstrip(".")
        if base in KW or base in own:
            continue
        assert base in listed, n


def test_doc_urls_are_mql5_com_only():
    for l in read(DOCS).splitlines():
        if l.strip() and not l.startswith("#"):
            assert l.split("\t")[1].startswith("https://www.mql5.com/")


# ------------------------------------------------------------------ calendar script
def test_calendar_script():
    assert "FILE_COMMON" in SCODE and "CalendarValueHistory(" in SCODE and "CalendarEventByCurrency(" in SCODE
    assert "NextMonthStart" in SCODE and "InpStartDate  = \"2021.12.01\"" in SSRC
    assert 'InpCurrencies = "USD,JPY"' in SSRC
    assert "CALENDAR_IMPORTANCE_HIGH" in SCODE and "CALENDAR_TIMEMODE_DATETIME" in SCODE
    assert "SERVER time" in SSRC and "TRADE SERVER TIME" in SSRC
    assert "ArraySort(lines" not in SCODE   # ArraySort is for numeric arrays only
    assert 'InpFileName   = "itre_calendar.csv"' in SSRC
    assert "#property script_show_inputs" in SSRC
