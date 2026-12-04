# -*- coding: utf-8 -*-
"""Static checks of Mt5BotCloseVolume.mq5. There is no MQL5 compiler in the test environment, so these tests
only catch what a text scan can catch (typos, unbalanced brackets, undocumented or undeclared names, safety
structure). They do NOT prove that the file compiles."""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MQ5 = os.path.join(ROOT, "Mt5BotCloseVolume.mq5")
IDS = os.path.join(HERE, "mql5_doc_identifiers_closevol.txt")
FUNCS = os.path.join(HERE, "mql5_doc_functions_closevol.txt")

TYPES = {"int", "long", "uint", "ulong", "double", "bool", "string", "datetime", "ushort", "uchar", "void",
         "MqlTick", "MqlTradeRequest", "MqlTradeResult", "MqlRates"}
KEYWORDS = {"if", "else", "for", "while", "return", "break", "continue", "true", "false", "const", "input",
            "enum", "static", "do", "switch", "case", "default"}
PREDEFINED = {"_Symbol", "_Point", "_Digits", "_Period", "_LastError"}
EVENT_HANDLERS = {"OnInit", "OnTick", "OnTester", "OnDeinit"}
ENUM_MEMBERS = {
    "ENUM_DIR_RULE": ["DIR_SPIKE_NET", "DIR_BIGGEST_SPIKE", "DIR_WINDOW_MOVE"],
    "ENUM_SPIKE_RULE": ["SPIKE_MULT_OF_NORMAL", "SPIKE_HIGHEST_OF_LOOKBACK", "SPIKE_HIGHEST_OF_SESSION"],
    "ENUM_ENTRY_TIMING": ["ENTRY_AFTER_FIRST_SPIKE", "ENTRY_AT_WINDOW_END", "ENTRY_NEXT_OPEN"],
    "ENUM_STOP_RULE": ["STOP_BEHIND_SPIKE_CANDLE", "STOP_BEHIND_WINDOW", "STOP_BEHIND_SESSION", "STOP_ATR",
                       "STOP_POINTS"],
    "ENUM_EXIT_RULE": ["EXIT_AFTER_NEXT_OPEN", "EXIT_BEFORE_NEXT_CLOSE", "EXIT_FIXED_TIME"],
    "ENUM_CLOSE_SOURCE": ["CLOSE_FROM_SYMBOL_SESSIONS", "CLOSE_LEARNED", "CLOSE_FIXED_HHMM"],
}
ALL_ENUM_MEMBERS = set(m for v in ENUM_MEMBERS.values() for m in v)


def read():
    with open(MQ5, encoding="utf-8") as f:
        return f.read()


def strip(src, keep_strings=False):
    out = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        two = src[i:i + 2]
        if two == "//":
            while i < n and src[i] != "\n":
                i += 1
        elif two == "/*":
            j = src.find("*/", i + 2)
            assert j >= 0, "unterminated block comment"
            i = j + 2
        elif c in "\"'":
            j = i + 1
            while j < n and src[j] != c:
                if src[j] == "\\":
                    j += 1
                assert src[j] != "\n", "unterminated literal at offset %d" % i
                j += 1
            assert j < n, "unterminated literal"
            out.append(src[i:j + 1] if keep_strings else c + c)
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def code_no_preproc(keep_strings=False):
    code = strip(read(), keep_strings)
    return "\n".join("" if ln.lstrip().startswith("#") else ln for ln in code.split("\n"))


def split_top(code):
    """Returns (functions, global_text). functions = list of (name, header, body)."""
    funcs = []
    glob = []
    depth = 0
    head_start = 0
    body_start = 0
    header = ""
    for i, ch in enumerate(code):
        if ch == "{":
            if depth == 0:
                header = code[head_start:i]
                glob.append(header if header.strip().startswith("enum") else "")
                body_start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            assert depth >= 0, "unbalanced } at offset %d" % i
            if depth == 0:
                h = header.strip()
                if not h.startswith("enum"):
                    m = re.search(r"(\w+)\s*\(", h)
                    assert m, "cannot read function header %r" % h
                    funcs.append((m.group(1), h, code[body_start:i + 1]))
                head_start = i + 1
        elif ch == ";" and depth == 0:
            glob.append(code[head_start:i + 1])
            head_start = i + 1
    assert depth == 0, "unclosed {"
    return funcs, "\n".join(glob)


# ---------------------------------------------------------------------------------------------
def test_file_is_plain_ascii_without_include_or_class():
    src = read()
    src.encode("ascii")
    code = strip(src)
    assert "#include" not in code
    assert not re.search(r"\b(class|template|struct|virtual|new|delete|import)\b", code)
    assert "#property strict" not in code
    assert '#property version     "1.10"' in src and 'SCRIPT_VERSION  "Mt5BotCloseVolume 1.1.0"' in src


def test_brackets_balanced_overall_and_per_function():
    code = strip(read())
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    line = 1
    for ch in code:
        if ch == "\n":
            line += 1
        if ch in "([{":
            stack.append((ch, line))
        elif ch in ")]}":
            assert stack, "unbalanced %s at line %d" % (ch, line)
            op, ol = stack.pop()
            assert op == pairs[ch], "%s at line %d closes %s from line %d" % (ch, line, op, ol)
    assert not stack, "unclosed %s" % (stack[-1],)
    funcs, _ = split_top(code_no_preproc())
    assert len(funcs) >= 30
    for name, header, body in funcs:
        assert body.count("{") == body.count("}"), name
        assert body.count("(") == body.count(")"), name
        assert body.count("[") == body.count("]"), name
        assert header.count("(") == header.count(")"), name


def test_statements_end_properly():
    lines = strip(read()).split("\n")
    depth = 0
    first = ""
    for no, ln in enumerate(lines, 1):
        s = ln.strip()
        if depth == 0:
            first = s
        depth += s.count("(") + s.count("[") - s.count(")") - s.count("]")
        assert depth >= 0, "line %d: too many closing brackets" % no
        if not s or s.startswith("#") or depth > 0:
            continue
        if s[-1] in ";{},=+-*/&|<>?:" and not s.endswith("++") and not s.endswith("--"):
            continue
        if re.match(r"^(if|for|while|else|enum)\b", first) or s in ("{", "}", "};") \
                or re.match(r"^\w+\s*=\s*\d+$", s):
            continue
        nxt = ""
        for later in lines[no:]:
            if later.strip():
                nxt = later.strip()
                break
        if nxt.startswith("{") and re.match(r"^[A-Za-z_]\w*\s+\w+\s*\(", first):
            continue
        raise AssertionError("line %d looks unterminated: %r" % (no, ln))
    assert depth == 0


def test_every_constant_is_documented_and_none_is_stale():
    with open(IDS) as f:
        documented = set(x.strip() for x in f if x.strip())
    src = read()
    code = code_no_preproc(keep_strings=False)
    defines = set(re.findall(r"#define\s+(\w+)", src))
    enum_members = set(re.findall(r"\b([A-Z][A-Z0-9_]{2,})\s*=\s*\d", code))
    assert enum_members == ALL_ENUM_MEMBERS
    own_funcs = set(n for n, _, _ in split_top(code)[0])
    caps = set(re.findall(r"\b([A-Z][A-Z0-9_]{2,})\b", code))
    caps = set(c for c in caps if not c.startswith("ENUM_") and c not in own_funcs)
    used = caps - defines - enum_members
    missing = sorted(used - documented)
    assert not missing, "not in mql5_doc_identifiers_closevol.txt (verify against the MQL5 docs first): %s" % missing
    stale = sorted(documented - used)
    assert not stale, "listed but unused: %s" % stale
    # enumeration types used
    enums = set(re.findall(r"\b(ENUM_[A-Z_]+)\b", code))
    assert enums == {"ENUM_DIR_RULE", "ENUM_SPIKE_RULE", "ENUM_ENTRY_TIMING", "ENUM_STOP_RULE", "ENUM_EXIT_RULE",
                     "ENUM_CLOSE_SOURCE", "ENUM_DAY_OF_WEEK", "ENUM_ORDER_TYPE_FILLING", "ENUM_SYMBOL_CALC_MODE",
                     "ENUM_SYMBOL_SWAP_MODE", "ENUM_ACCOUNT_MARGIN_MODE", "ENUM_TIMEFRAMES"}


def test_every_called_function_is_documented_or_defined_before_use():
    with open(FUNCS) as f:
        documented = set(x.strip() for x in f if x.strip())
    code = code_no_preproc()
    funcs, _ = split_top(code)
    names = [n for n, _, _ in funcs]
    assert len(names) == len(set(names)), "a function is defined twice"
    own = set(names)
    called_all = set()
    for idx, (name, header, body) in enumerate(funcs):
        calls = set(re.findall(r"(?<![\w.])([A-Za-z_]\w*)\s*\(", body))
        calls -= KEYWORDS | TYPES
        called_all |= calls
        for c in calls:
            if c in own:
                assert names.index(c) < idx or c == name, \
                    "%s calls %s which is defined later (MQL5 order discipline)" % (name, c)
            else:
                assert c in documented or c.startswith("Mql"), "%s calls undocumented function %s" % (name, c)
    builtins_used = called_all - own
    stale = sorted(documented - builtins_used)
    assert not stale, "listed but unused: %s" % stale
    # every helper (not an event handler) is called somewhere; no declaration without definition exists
    for n in own - EVENT_HANDLERS:
        assert n in called_all, "function %s is defined but never called" % n
    glob = split_top(code)[1]
    assert not re.search(r"^\s*(?:[A-Za-z_]\w*\s+)+\w+\s*\([^)]*\)\s*;", glob, re.M), "a prototype-only declaration"
    for h in EVENT_HANDLERS:
        assert h in own


def test_no_undeclared_variables_simple_scan():
    code = code_no_preproc()
    src = read()
    defines = set(re.findall(r"#define\s+(\w+)", src))
    funcs, glob = split_top(code)
    own = set(n for n, _, _ in funcs)
    with open(FUNCS) as f:
        builtin_funcs = set(x.strip() for x in f if x.strip())
    decl_re = re.compile(r"(?:\bconst\s+)?\b(?:%s|ENUM_[A-Z_]+)\s*&?\s*(\w+)\s*(?=[\[=;,)])" % "|".join(sorted(TYPES)))
    glob_decl = set(decl_re.findall(glob))
    glob_decl |= set(re.findall(r"\binput\s+\w+\s+(\w+)", glob))
    assert {"InpMagic", "g_dir", "g_files_on"} <= glob_decl
    for name, header, body in funcs:
        local = glob_decl | set(decl_re.findall(header + body))
        text = header + body
        for m in re.finditer(r"(?<![\w.])([A-Za-z_]\w*)\b", text):
            tok = m.group(1)
            if tok in KEYWORDS or tok in TYPES or tok in PREDEFINED or tok in own or tok in builtin_funcs:
                continue
            if tok in defines or re.match(r"^[A-Z][A-Z0-9_]*$", tok) or tok.startswith("ENUM_") or tok.startswith("Mql"):
                continue
            assert tok in local, "%s: '%s' is used but not declared (simple scan)" % (name, tok)


def test_single_ordersend_inside_guarded_function():
    code = code_no_preproc()
    funcs, _ = split_top(code)
    holders = [n for n, _, body in funcs if re.search(r"\bOrderSend\s*\(", body)]
    assert holders == ["EASend"]
    body = [b for n, _, b in funcs if n == "EASend"][0]
    guard = re.search(r"if\s*\(\s*!\s*TradingAllowed\s*\(\s*\)\s*\)\s*\{[^}]*return\s+false\s*;", body)
    assert guard, "EASend must refuse when TradingAllowed() is false"
    assert guard.start() < body.index("OrderSend"), "the guard must come before OrderSend"
    # only plain deal requests: no pending orders, modifications or removals
    assert set(re.findall(r"\bTRADE_ACTION_\w+", code)) == {"TRADE_ACTION_DEAL"}
    assert not re.search(r"\bORDER_TYPE_(BUY|SELL)_(LIMIT|STOP)", code)


def test_trading_allowed_is_tester_or_demo_or_contest_only():
    code = code_no_preproc()
    funcs, _ = split_top(code)
    body = [b for n, _, b in funcs if n == "TradingAllowed"][0]
    assert "MQLInfoInteger(MQL_TESTER)" in body
    assert "ACCOUNT_TRADE_MODE_DEMO" in body and "ACCOUNT_TRADE_MODE_CONTEST" in body
    assert "ACCOUNT_TRADE_MODE_REAL" not in code
    assert body.rstrip().endswith("return false;\n  }")
    # returns true only in exactly three places: tester, demo, contest
    assert body.count("return true;") == 3
    init = [b for n, _, b in funcs if n == "OnInit"][0]
    first_if = re.search(r"if\s*\(\s*!\s*TradingAllowed\s*\(\s*\)\s*\)\s*\{[^}]*return\s+INIT_FAILED\s*;", init)
    assert first_if and first_if.start() < 40, "the safety check must be the first thing OnInit does"
    assert "Alert(" in init[first_if.start():first_if.end()]


def test_no_account_identifying_or_path_value_is_read_or_written():
    src = strip(read())
    for w in ["ACCOUNT_LOGIN", "ACCOUNT_NAME", "ACCOUNT_SERVER", "ACCOUNT_COMPANY", "ACCOUNT_EQUITY",
              "ACCOUNT_PROFIT", "ACCOUNT_CREDIT", "TERMINAL_PATH", "TERMINAL_DATA_PATH",
              "TERMINAL_COMMONDATA_PATH", "TERMINAL_NAME", "TERMINAL_COMPANY", "TerminalInfoString",
              "CTrade", "SYMBOL_PATH", "MQL5InfoString", "MQLInfoString", "TerminalInfoString"]:
        assert w not in src, "forbidden word %s" % w
    assert set(re.findall(r"AccountInfoString\((\w+)\)", src)) == {"ACCOUNT_CURRENCY"}
    assert set(re.findall(r"AccountInfoInteger\((\w+)\)", src)) == {"ACCOUNT_TRADE_MODE", "ACCOUNT_LEVERAGE",
                                                                    "ACCOUNT_MARGIN_MODE"}
    assert set(re.findall(r"AccountInfoDouble\((\w+)\)", src)) == {"ACCOUNT_BALANCE", "ACCOUNT_MARGIN_FREE"}
    # the free margin is only used for the margin check, never written to a file
    funcs, _ = split_top(code_no_preproc())
    for n, _, body in funcs:
        if "ACCOUNT_MARGIN_FREE" in body:
            assert n == "TryEnter"
    for n, _, body in funcs:
        if "ACCOUNT_BALANCE" in body:
            assert n in ("TryEnter", "WriteRunInfo", "OnInit")
    # deal comments are cleaned, only this EA's own symbol and magic are written
    wd = [b for n, _, b in funcs if n == "WriteDeals"][0]
    assert "DEAL_SYMBOL) != _Symbol" in wd and "InpMagic" in wd


def test_no_files_in_optimisation_and_file_functions_are_guarded():
    code = code_no_preproc()
    funcs, _ = split_top(code)
    bodies = dict((n, b) for n, _, b in funcs)
    assert "g_files_on = (MQLInfoInteger(MQL_OPTIMIZATION) == 0);" in bodies["OnInit"]
    for fn in ("WriteDeals", "WriteRunInfo"):
        assert re.search(r"\{\s*if\s*\(\s*!g_files_on\s*\)\s*return", bodies[fn]), fn
    # FileOpen is reached only through the Txt* helpers; those are called only from guarded places
    callers = [n for n, _, b in funcs if re.search(r"\bFileOpen\s*\(", b)]
    assert sorted(callers) == ["TxtOpenAppend", "TxtOpenRewrite"]
    init = bodies["OnInit"]
    assert re.search(r"if\s*\(\s*g_files_on\s*\)\s*\{[^}]*TxtOpenRewrite", init, re.S)
    for n, b in bodies.items():
        if n in ("OnInit", "WriteDeals", "WriteRunInfo", "TxtReplace"):
            continue
        assert "TxtOpenRewrite" not in b or n in ("TxtReplace",), n
    assert "g_sess_h == INVALID_HANDLE" in bodies["WriteSessionRow"]
    # OnTester: files only when enabled; profit factor with at least 30 trades, else 0
    t = bodies["OnTester"]
    assert "if(g_files_on)" in t
    assert "TesterStatistics(STAT_TRADES)" in t and "trades < 30.0" in t and "return 0.0;" in t
    assert "return TesterStatistics(STAT_PROFIT_FACTOR);" in t


def test_inputs_and_defaults_as_specified():
    code = strip(read())
    got = {}
    order = []
    for m in re.finditer(r"^input\s+(\w+)\s+(\w+)\s*=\s*([^;]+);", code, re.M):
        got[m.group(2)] = (m.group(1), m.group(3).strip())
        order.append(m.group(2))
    expected = {
        "InpSpikeRule": ("ENUM_SPIKE_RULE", "SPIKE_HIGHEST_OF_LOOKBACK"),
        "InpEntryTiming": ("ENUM_ENTRY_TIMING", "ENTRY_AFTER_FIRST_SPIKE"),
        "InpStopRule": ("ENUM_STOP_RULE", "STOP_BEHIND_WINDOW"),
        "InpExitRule": ("ENUM_EXIT_RULE", "EXIT_BEFORE_NEXT_CLOSE"),
        "InpCloseSource": ("ENUM_CLOSE_SOURCE", "CLOSE_FROM_SYMBOL_SESSIONS"),
        "InpCloseTimeHHMM": ("string", '""'),
        "InpBreakMinutes": ("int", "45"), "InpWindowMinutes": ("int", "15"), "InpLastEntryMinutes": ("int", "1"),
        "InpBaselineBars": ("int", "240"), "InpSpikeMult": ("double", "3.0"),
        "InpBaselineSameSession": ("bool", "true"), "InpSpikeLookbackBars": ("int", "60"),
        "InpMinBodyFraction": ("double", "0.0"), "InpMinSpikes": ("int", "1"),
        "InpDirectionRule": ("ENUM_DIR_RULE", "DIR_SPIKE_NET"), "InpFollow": ("bool", "true"),
        "InpAllowLong": ("bool", "true"), "InpAllowShort": ("bool", "true"), "InpTradeOnFridays": ("bool", "true"),
        "InpMaxSpreadPoints": ("int", "0"), "InpConfirmMinutes": ("int", "0"), "InpEntryDelayMinutes": ("int", "0"),
        "InpEntryWaitMinutes": ("int", "30"),
        "InpStopBufferPoints": ("int", "0"), "InpStopBufferAtrFrac": ("double", "0.0"), "InpAtrDays": ("int", "14"),
        "InpStopAtrMult": ("double", "0.5"), "InpStopPoints": ("int", "0"), "InpTakeProfitR": ("double", "0.0"),
        "InpExitMinutesAfterOpen": ("int", "0"), "InpExitMinutesBeforeClose": ("int", "5"),
        "InpExitTimeHHMM": ("string", '""'), "InpMaxHoldSessions": ("int", "2"),
        "InpFixedLots": ("double", "0.0"), "InpRiskPercent": ("double", "0.5"),
        "InpMinRiskDistanceAtrFrac": ("double", "0.10"), "InpMaxLots": ("double", "0.0"),
        "InpMagic": ("ulong", "20261204"), "InpDeviation": ("int", "20"),
    }
    assert got == expected
    # the four choices come first so that the lead can change their defaults at the top of the list
    assert order[:4] == ["InpSpikeRule", "InpEntryTiming", "InpStopRule", "InpExitRule"]
    # enumerations: members present with the documented values, names unique
    for name, members in ENUM_MEMBERS.items():
        body = re.search(r"enum\s+%s\s*\{([^}]*)\}" % name, code).group(1)
        found = re.findall(r"\b([A-Z][A-Z0-9_]+)\s*=\s*(\d+)", body)
        assert [f[0] for f in found] == members, name
        assert [int(f[1]) for f in found] == list(range(len(members))), name
    all_members = [m for v in ENUM_MEMBERS.values() for m in v]
    assert len(all_members) == len(set(all_members))
    # every input is written to run_info.tsv
    funcs, _ = split_top(code_no_preproc(keep_strings=True))
    ri = [b for n, _, b in funcs if n == "WriteRunInfo"][0]
    for name in expected:
        assert re.search(r"\(\"%s\"," % name, ri), "%s not in run_info" % name
    assert "SCRIPT_VERSION" in ri


SESSIONS_COLUMNS = [
    "first_bar_time", "last_bar_time", "close_time", "close_source", "window_start_time", "n_window_bars",
    "baseline_median", "n_spikes", "max_rel_volume", "spike_net_signed_volume", "biggest_spike_sign",
    "window_move_points", "spike_rule", "spike_bar_time", "spike_volume", "spike_reference", "direction",
    "entry_timing", "action", "d1_atr", "stop_rule", "stop_distance_points", "sizing_distance_points",
    "spread_points_at_entry", "lots", "planned_risk_money", "entry_time", "entry_price", "stop_price",
    "position_ticket", "skip_reason"]


def test_tsv_headers_and_row_widths():
    src = read()
    sess = re.search(r'#define SESSIONS_HEADER "([^"]+)"', src).group(1).replace("\\n", "").split("\\t")
    assert sess == SESSIONS_COLUMNS
    # the Mac collect command reads columns 1 and 2 (epoch times of bars) of sessions.tsv and column 4 of deals.tsv
    assert sess[0] == "first_bar_time" and sess[1] == "last_bar_time"
    deals = re.search(r'#define DEALS_HEADER\s+"([^"]+)"', src).group(1).replace("\\n", "").split("\\t")
    bench = open(os.path.join(ROOT, "..", "bench_v1", "Mt5BotBench.mq5"), encoding="utf-8").read()
    bench_deals = re.search(r'#define DEALS_HEADER "([^"]+)"', bench).group(1).replace("\\n", "").split("\\t")
    assert deals == bench_deals and len(deals) == 17 and deals[3] == "time"
    funcs, _ = split_top(code_no_preproc(keep_strings=True))
    bodies = dict((n, b) for n, _, b in funcs)
    wr = bodies["WriteSessionRow"]
    assert wr.count('+ "\\t";') == len(sess) - 1
    assert wr.count('+ "\\n";') == 1
    assert "g_row_t1" in wr.split("\n")[wr.split("\n").index([x for x in wr.split("\n") if "g_row_t1" in x][0])]
    first_two = [x for x in wr.split("\n") if x.strip().startswith("r = r +")][:2]
    assert "g_row_t1" in first_two[0] and "g_row_t2" in first_two[1]
    assert bodies["WriteDeals"].count('"\\t"') == 16


def test_folder_and_encoding_conventions():
    code = strip(read(), keep_strings=True)
    assert '#define OUT_DIR         "mt5bot_closevol"' in read()
    assert 'g_dir = OUT_DIR + "\\\\" + SafeName(_Symbol);' in code
    assert "FILE_COMMON" in code and "CP_UTF8" in code
    for f in ("sessions.tsv", "deals.tsv", "run_info.tsv"):
        assert f in code


def test_all_bar_logic_is_on_m1_and_d1_only():
    code = strip(read())
    assert "PERIOD_CURRENT" not in code and "_Period" not in re.sub(r"\(ENUM_TIMEFRAMES\)_Period", "", code)
    for m in re.finditer(r"(iTime|iOpen|CopyRates)\s*\(\s*_Symbol\s*,\s*(\w+)", code):
        assert m.group(2) in ("PERIOD_M1", "PERIOD_D1"), m.group(0)
    assert "iATR" not in code and "iMA" not in code


def test_new_functions_and_structure():
    code = code_no_preproc()
    funcs, _ = split_top(code)
    bodies = dict((n, b) for n, _, b in funcs)
    # session sheet of the symbol is read in exactly one place
    assert [n for n, b in bodies.items() if "SymbolInfoSessionTrade" in b] == ["AddDayCloses"]
    # merge by InpBreakMinutes, close only for ends inside (00:00, 24:00] of the day
    assert "InpBreakMinutes" in bodies["AddDayCloses"] and "cur_e <= 86400" in bodies["AddDayCloses"]
    # the forming bar (index 0) is used only to detect a new bar (OnTick) and for the confirmation price
    for n, b in bodies.items():
        for m in re.finditer(r"(iTime|iOpen|iClose|iHigh|iLow|iVolume)\s*\(\s*_Symbol\s*,\s*PERIOD_M1\s*,\s*(\w+)\s*\)", b):
            if m.group(2) == "0":
                assert (n, m.group(1)) in (("OnTick", "iTime"), ("StartSessionNextOpen", "iOpen")), (n, m.group(0))
    assert "iTime(_Symbol, PERIOD_M1, 1)" in bodies["HandleNewM1"]
    # no CopyRates with a start position of 0 (the forming bar) on M1
    assert not re.search(r"CopyRates\(\s*_Symbol\s*,\s*PERIOD_M1\s*,\s*0\s*,", code)
    # the scan stops at the last COMPLETED bar given by the caller and checks it exists
    assert "r[last].time != last_bar" in bodies["ScanWindow"]
    # entry window: bars from close - W up to (not including) close - L; entry never at or after the close
    hc = bodies["HandleCloseLogic"]
    assert "t1 >= ws && t1 < we" in hc
    pe = bodies["ProcessEntry"]
    assert "now >= g_inst_close" in pe and "g_last_m1 > g_inst_we" in pe
    # Friday switch
    assert "InpTradeOnFridays" in bodies["StartInstance"] and "== 5" in bodies["StartInstance"]
    # a close == open candle gives no direction: Sgn of the difference, first-spike slot needs s != 0
    assert "Sgn(r[k].close - r[k].open)" in bodies["ScanWindow"] and "s != 0 && g_cd_time[0] == 0" in bodies["ScanWindow"]
    # sizing
    te = bodies["TryEnter"]
    assert "InpMinRiskDistanceAtrFrac" in te and "InpMaxLots" in bodies["NormalizeLots"]
    # day without a known close: no trade, reason logged
    assert "g_days_no_close" in bodies["EnsureCloses"]
    funcs_s, _ = split_top(code_no_preproc(keep_strings=True))
    assert "close_unknown" in [bd for n, _, bd in funcs_s if n == "CloseList"][0]
    # ENTRY_NEXT_OPEN needs an ATR or points stop
    assert "ENTRY_NEXT_OPEN needs InpStopRule" in read()
