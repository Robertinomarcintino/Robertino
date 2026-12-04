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
    "ENUM_DIR_RULE": ["DIR_SPIKE_NET", "DIR_BIGGEST_SPIKE", "DIR_WINDOW_MOVE", "DIR_SPIKE_CLUSTER",
                      "DIR_SPIKE_CANDLE", "DIR_SPIKE_HELD"],
    "ENUM_SPIKE_RULE": ["SPIKE_MULT_OF_NORMAL", "SPIKE_HIGHEST_OF_LOOKBACK", "SPIKE_HIGHEST_OF_SESSION",
                        "SPIKE_PEAK_BEFORE_CLOSE"],
    "ENUM_ENTRY_TIMING": ["ENTRY_AFTER_FIRST_SPIKE", "ENTRY_AT_WINDOW_END", "ENTRY_NEXT_OPEN",
                          "ENTRY_AT_SESSION_END"],
    "ENUM_STOP_RULE": ["STOP_BEHIND_SPIKE_CANDLE", "STOP_BEHIND_WINDOW", "STOP_BEHIND_SESSION", "STOP_ATR",
                       "STOP_POINTS", "STOP_BEHIND_LAST_SWING"],
    "ENUM_EXIT_RULE": ["EXIT_AFTER_NEXT_OPEN", "EXIT_BEFORE_NEXT_CLOSE", "EXIT_FIXED_TIME"],
    "ENUM_CLOSE_SOURCE": ["CLOSE_FROM_SYMBOL_SESSIONS", "CLOSE_LEARNED", "CLOSE_FIXED_HHMM"],
    "ENUM_TIGHT_ACTION": ["TIGHT_SKIP", "TIGHT_WIDEN"],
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
    assert '#property version     "1.30"' in src and 'SCRIPT_VERSION  "Mt5BotCloseVolume 1.3.0"' in src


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
        if re.match(r'^input\s+group\s+""$', s):       # `input group "Heading"` has no semicolon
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
                     "ENUM_CLOSE_SOURCE", "ENUM_TIGHT_ACTION", "ENUM_DAY_OF_WEEK", "ENUM_ORDER_TYPE_FILLING", "ENUM_SYMBOL_CALC_MODE",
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
    # only market deals and the stop / target change of an open position (1.3.0): no pending orders or removals
    assert set(re.findall(r"\bTRADE_ACTION_\w+", code)) == {"TRADE_ACTION_DEAL", "TRADE_ACTION_SLTP"}
    assert code.count("OrderSend(") == 1
    # every EASend call passes the sltp_only flag; only TryBreakEven passes true
    users = [n for n, _, b in funcs if re.search(r"\bEASend\s*\(", b) and n != "EASend"]
    assert sorted(users) == ["ClosePosition", "TryBreakEven", "TryEnter"]
    for n, _, b in funcs:
        if n == "TryBreakEven":
            assert re.search(r"EASend\([^;]*,\s*true\)", b)
        elif n in ("ClosePosition", "TryEnter"):
            assert re.search(r"EASend\([^;]*,\s*false\)", b) and not re.search(r"EASend\([^;]*,\s*true\)", b)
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
        "InpSpikeRule": ("ENUM_SPIKE_RULE", "SPIKE_PEAK_BEFORE_CLOSE"),
        "InpSpikeSearchFromMin": ("int", "150"), "InpSpikeSearchToMin": ("int", "20"),
        "InpSpikeMinRatio": ("double", "0.0"), "InpClusterMinutes": ("int", "1"), "InpSwingBars": ("int", "5"),
        "InpEntryTiming": ("ENUM_ENTRY_TIMING", "ENTRY_AT_SESSION_END"),
        "InpStopRule": ("ENUM_STOP_RULE", "STOP_BEHIND_LAST_SWING"),
        "InpExitRule": ("ENUM_EXIT_RULE", "EXIT_BEFORE_NEXT_CLOSE"),
        "InpCloseSource": ("ENUM_CLOSE_SOURCE", "CLOSE_FROM_SYMBOL_SESSIONS"),
        "InpCloseTimeHHMM": ("string", '""'),
        "InpBreakMinutes": ("int", "45"), "InpWindowMinutes": ("int", "15"), "InpLastEntryMinutes": ("int", "2"),
        "InpBaselineBars": ("int", "240"), "InpSpikeMult": ("double", "3.0"),
        "InpBaselineSameSession": ("bool", "true"), "InpSpikeLookbackBars": ("int", "60"),
        "InpMinBodyFraction": ("double", "0.0"), "InpMinSpikes": ("int", "1"),
        "InpDirectionRule": ("ENUM_DIR_RULE", "DIR_SPIKE_CLUSTER"), "InpFollow": ("bool", "true"),
        "InpAllowLong": ("bool", "true"), "InpAllowShort": ("bool", "true"), "InpTradeOnFridays": ("bool", "true"),
        "InpMaxSpreadPoints": ("int", "0"), "InpConfirmMinutes": ("int", "0"), "InpEntryDelayMinutes": ("int", "0"),
        "InpEntryWaitMinutes": ("int", "30"),
        "InpStopBufferPoints": ("int", "0"), "InpStopBufferAtrFrac": ("double", "0.05"), "InpAtrDays": ("int", "14"),
        "InpStopAtrMult": ("double", "0.5"), "InpStopPoints": ("int", "0"), "InpTakeProfitR": ("double", "0.0"),
        "InpAtrStopUsesBuffer": ("bool", "true"), "InpTakeProfitAtrFrac": ("double", "0.0"),
        "InpMinStopSpreads": ("double", "0.0"), "InpTightStopAction": ("ENUM_TIGHT_ACTION", "TIGHT_SKIP"),
        "InpBreakEvenAtrFrac": ("double", "0.0"), "InpBreakEvenR": ("double", "0.0"),
        "InpBreakEvenLockPoints": ("int", "0"), "InpMaxRiskOverrun": ("double", "2.0"),
        "InpExitMinutesAfterOpen": ("int", "60"), "InpExitMinutesBeforeClose": ("int", "5"),
        "InpExitTimeHHMM": ("string", '""'), "InpMaxHoldSessions": ("int", "2"),
        "InpFixedLots": ("double", "0.0"), "InpRiskPercent": ("double", "0.5"),
        "InpMinRiskDistanceAtrFrac": ("double", "0.10"), "InpMaxLots": ("double", "0.0"),
        "InpMagic": ("ulong", "20261204"), "InpDeviation": ("int", "20"),
    }
    assert got == expected
    # each group starts with its choice; the five choices appear in the order of the groups
    choices = [x for x in order if x in ("InpSpikeRule", "InpDirectionRule", "InpEntryTiming", "InpStopRule",
                                         "InpExitRule")]
    assert choices == ["InpSpikeRule", "InpDirectionRule", "InpEntryTiming", "InpStopRule", "InpExitRule"]
    assert order[0] == "InpSpikeRule"
    # groups with plain headings, every input has a comment
    heads = re.findall(r'^input\s+group\s+"([^"]+)"', strip(read(), keep_strings=True), re.M)
    assert [h.split(":")[0] for h in heads] == ["Spike", "Direction", "Entry", "Stop", "Break-even", "Exit next day", "Size",
                                                 "Session times", "Other"]
    for ln in read().split("\n"):
        if re.match(r"^input\s+(?!group)", ln):
            assert "//" in ln and len(ln.split("//", 1)[1].strip()) > 5, "input without a plain comment: " + ln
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
    "position_ticket", "skip_reason", "spike_ratio", "cluster_move_points", "direction_rule", "swing_bar_time",
    "swing_price", "session_high", "session_low", "close_symbol_time", "close_learned_time", "close_check",
    "stop_in_spreads", "min_stop_action", "target_price", "breakeven_rule"]
POSITIONS_COLUMNS = [
    "position_ticket", "entry_time", "exit_time", "side", "volume", "entry_price", "stop_at_entry", "stop_at_exit",
    "exit_price", "exit_kind", "breakeven_time", "max_favourable_points", "max_adverse_points", "net_money"]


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
    # 1.3.0: the new session columns are at the END; the old 41 columns keep their places
    assert sess[:41] == SESSIONS_COLUMNS[:41] and sess[41:] == SESSIONS_COLUMNS[41:] and len(sess) == 45
    pos = re.search(r'#define POSITIONS_HEADER\s+"([^"]+)"', src).group(1).replace("\\n", "").split("\\t")
    assert pos == POSITIONS_COLUMNS
    fr = bodies["FinishTracked"]
    assert fr.count('"\\t"') + fr.count('"\\t";') >= 10 and fr.count('"\\n"') == 1
    # no account identity in the positions file (only ticket, times, prices, money of this EA's own position)
    assert "ACCOUNT_" not in fr and "AccountInfo" not in fr


def test_folder_and_encoding_conventions():
    code = strip(read(), keep_strings=True)
    assert '#define OUT_DIR         "mt5bot_closevol"' in read()
    assert 'g_dir = OUT_DIR + "\\\\" + SafeName(_Symbol);' in code
    assert "FILE_COMMON" in code and "CP_UTF8" in code
    for f in ("sessions.tsv", "deals.tsv", "positions.tsv", "run_info.tsv"):
        assert f in code


def test_all_bar_logic_is_on_m1_and_d1_only():
    code = strip(read())
    assert "PERIOD_CURRENT" not in code and "_Period" not in re.sub(r"\(ENUM_TIMEFRAMES\)_Period", "", code)
    for m in re.finditer(r"(iTime|iOpen|iClose|iHigh|iLow|CopyRates)\s*\(\s*_Symbol\s*,\s*(\w+)", code):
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


def test_version_1_2_0_default_mode_text():
    code = code_no_preproc()
    funcs, _ = split_top(code)
    bodies = dict((n, b) for n, _, b in funcs)
    # spike bar P: highest tick volume in [close - From, close - To], earliest if tied (strictly greater only)
    sp = bodies["ScanSpikePeak"]
    assert "(long)close_time - (long)InpSpikeSearchFromMin * 60" in sp
    assert "(long)close_time - (long)InpSpikeSearchToMin * 60" in sp
    assert "if(r[i].time < tlo)" in sp and "if(r[i].time > thi)" in sp          # both borders inclusive
    assert "(long)r[i].tick_volume > pv" in sp and "pv = -1;" in sp              # strictly higher: the earliest wins
    # only completed bars: the copy ends at last_bar (the last completed bar), no bar index 0 anywhere
    assert "CopyRates(_Symbol, PERIOD_M1, t_from, last_bar, r)" in sp and "r[last].time != last_bar" in sp
    assert not re.search(r"\b(iTime|iOpen|iClose|iHigh|iLow)\s*\(", sp)
    # ratio: median of InpSpikeLookbackBars bars of the same session before P, always logged
    assert "cnt >= InpSpikeLookbackBars" in sp and "g_row_ratio = (double)pv / med;" in sp
    assert "InpSpikeMinRatio > 0.0" in sp and "g_row_ratio < InpSpikeMinRatio" in sp
    # cluster: close of P+k minus open of P-k, neighbours must lie in the session and be completed
    assert "int ia = p - InpClusterMinutes;" in sp and "int ib = p + InpClusterMinutes;" in sp
    assert "diff = r[ib].close - r[ia].open;" in sp and "diff = r[p].close - r[p].open;" in sp
    assert "diff = r[h].close - r[ia].open;" in sp and "(long)close_time - 180" in sp
    assert "ia >= sidx" in sp and "ib <= last" in sp
    # zero difference gives no trade, via Sgn
    assert "dir_raw = Sgn(diff);" in sp and "if(dir_raw == 0)" in sp
    # swing: strictly higher / lower than InpSwingBars bars on each side, all completed (i + S <= last)
    assert "i <= last - InpSwingBars" in sp and "i = sidx + InpSwingBars" in sp
    assert "r[i].high <= r[i - m].high || r[i].high <= r[i + m].high" in sp
    assert "r[i].low >= r[i - m].low || r[i].low >= r[i + m].low" in sp
    # the session: the run of bars after the last pause of at least InpBreakMinutes
    assert "r[sidx].time - r[sidx - 1].time) >= brk" in sp
    # the swing level: most recent first, beyond the entry price, else the session extreme
    sw = bodies["PickSwingLevel"]
    assert "g_swl_price[j] < entry" in sw and "g_swh_price[j] > entry" in sw
    assert "return g_ref_ses_low;" in sw and "return g_ref_ses_high;" in sw
    assert "PickSwingLevel(is_buy, entry)" in bodies["TryEnter"]
    # entry: at the first tick at or after close - InpLastEntryMinutes, once, never later than a minute after
    hc = bodies["HandleCloseLogic"]
    assert "DecideAtSessionEnd(t1)" in hc and "bt >= we" in hc
    ds = bodies["DecideAtSessionEnd"]
    assert "(long)now > (long)g_inst_we + 60" in ds and 'ResolveRow("skipped_no_tick_at_session_end")' in read()
    assert "(long)now > (long)g_inst_we + 60" in bodies["ProcessEntry"]
    assert "g_last_m1 > g_inst_we" in bodies["ProcessEntry"]
    # one decision per close: the row is resolved, the instance ends (g_done_close)
    assert "g_done_close" in bodies["ResolveRow"]
    # session close consistency check: more than 5 minutes = mismatch, symbol sessions stay in use
    cp = bodies["CheckPreviousClose"]
    assert "bestd > 300" in cp and "mismatch" in read() and "CloseList(DayStart(prev)" in cp
    assert "CheckPreviousClose(prev)" in bodies["OnSessionStart"]
    # inputs belong together
    oi = bodies["OnInit"]
    assert "SPIKE_PEAK_BEFORE_CLOSE and ENTRY_AT_SESSION_END belong together" in read()
    assert "STOP_BEHIND_LAST_SWING needs ENTRY_AT_SESSION_END" in read()
    assert "InpSpikeSearchFromMin <= InpSpikeSearchToMin" in oi
    # the logged extra columns are written
    wr = bodies["WriteSessionRow"]
    for w in ("g_row_ratio", "g_row_cluster", "InpDirectionRule", "g_row_swing_time", "g_row_swing_price",
              "g_row_ses_high", "g_row_ses_low", "g_chk_sym", "g_chk_learned", "g_chk_text"):
        assert w in wr, w
    # 1.1.0 options are still reachable
    for name in ("SPIKE_MULT_OF_NORMAL", "SPIKE_HIGHEST_OF_LOOKBACK", "SPIKE_HIGHEST_OF_SESSION",
                 "ENTRY_AFTER_FIRST_SPIKE", "ENTRY_AT_WINDOW_END", "ENTRY_NEXT_OPEN", "DIR_SPIKE_NET",
                 "DIR_BIGGEST_SPIKE", "DIR_WINDOW_MOVE", "STOP_BEHIND_SPIKE_CANDLE", "STOP_ATR", "STOP_POINTS"):
        assert name in read()
    # exit after the next open uses the new input
    assert "InpExitMinutesAfterOpen" in bodies["ExitTimeForSession"]


def test_version_1_3_0_options_are_off_by_default_and_wired():
    src = read()
    code = code_no_preproc()
    funcs, _ = split_top(code)
    bodies = dict((n, b) for n, _, b in funcs)
    sb = dict((n, b) for n, _, b in split_top(code_no_preproc(keep_strings=True))[0])     # with string literals
    te = bodies["TryEnter"]
    # 1. stop usable with ENTRY_AT_SESSION_END: OnInit has no refusal that mixes it with these stop rules
    oi = bodies["OnInit"]
    for m in re.finditer(r"if\s*\(([^{]*)\)\s*\{", oi):
        cond = m.group(1)
        if "new_timing" in cond or "ENTRY_AT_SESSION_END" in cond:
            assert not re.search(r"STOP_ATR|STOP_POINTS|STOP_BEHIND_SESSION", cond), cond
    assert "InpStopRule != STOP_ATR || InpAtrStopUsesBuffer" in te
    assert "g_ref_ses_low = g_sc_ses_low;" in bodies["ApplyDecision"]            # session extremes reach the stop
    # 2. minimum stop distance: off at 0, both actions, both logged
    assert "InpMinStopSpreads > 0.0 && spr > 0.0" in te
    assert "InpTightStopAction == TIGHT_SKIP" in te and 'ResolveRow("skipped_stop_below_min_spreads")' in sb["TryEnter"]
    assert "InpMinStopSpreads * spr" in te and 'g_r_minact = "widened";' in sb["TryEnter"]
    assert 'g_r_minact = "skipped";' in sb["TryEnter"]
    # 3. break-even: off at 0, completed bar (index 1) only, once, tightening only, stops level, one send function
    tb = bodies["TrackBar"]
    assert "iClose(_Symbol, PERIOD_M1, 1)" in tb and "iHigh(_Symbol, PERIOD_M1, 1)" in tb
    assert "g_trk_be_done || g_trk_be_dist <= 0.0" in tb
    assert not re.search(r"i(Time|Open|Close|High|Low)\(_Symbol, PERIOD_M1, 0\)", tb)
    ts = bodies["TrackStart"]
    assert "InpBreakEvenAtrFrac > 0.0" in ts and "InpBreakEvenR > 0.0" in ts and "dr < g_trk_be_dist" in ts
    assert "MathAbs(fill - sl)" in ts
    bk = bodies["TryBreakEven"]
    assert "InpBreakEvenLockPoints" in bk and "POSITION_SL" in bk and "POSITION_TP" in bk
    assert "nsl > cur_sl" in bk and "nsl < cur_sl" in bk                           # only tightens
    assert "nsl >= tk.bid || tk.bid - nsl < minlvl" in bk and "nsl <= tk.ask || nsl - tk.ask < minlvl" in bk
    assert "SYMBOL_TRADE_STOPS_LEVEL" in bk and "g_trk_be_done = true;" in bk
    assert re.search(r'EASend\(g_trk_buy, g_trk_ticket, 0\.0, nsl, cur_tp, "closevol breakeven", true\)', sb["TryBreakEven"])
    assert "TrackBar()" in bodies["HandleNewM1"]
    ea = bodies["EASend"]
    assert "TRADE_ACTION_SLTP" in ea and ea.count("OrderSend(") == 1 and "req.position = position_ticket;" in ea
    assert ea.index("TradingAllowed") < ea.index("TRADE_ACTION_SLTP") < ea.index("OrderSend(")
    # 4. target in fractions of the day's range, nearer of the two, sent with the order
    assert "InpTakeProfitAtrFrac > 0.0" in te and "tpa < tpd" in te and "InpTakeProfitR * eff" in te
    assert 'EASend(is_buy, 0, lots, sl, tp, "closevol entry", false)' in sb["TryEnter"]
    assert "InpTakeProfitAtrFrac > 0.0" in te.split("need_atr =")[1].split(";")[0]
    # 5a. risk guard: off at 0; real stop distance; logged reason; 5b. margin check kept before the order
    assert "if(InpMaxRiskOverrun > 0.0)" in te and 'ResolveRow("skipped_risk_above_limit")' in sb["TryEnter"]
    assert "vmin * loss_real > InpMaxRiskOverrun * risk_money" in te
    st = sb["TryEnter"]
    assert st.index("skipped_risk_above_limit") < st.index("g_risk_above_target++")
    assert st.index("OrderCalcMargin") < st.index("skipped_insufficient_margin") < st.index('"closevol entry", false')
    assert "margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE)" in te
    assert "InpMaxRiskOverrun < 1.0" in oi
    # 6. logging: new session columns at the end, positions.tsv written by one function, exit kinds
    wr = sb["WriteSessionRow"]
    assert [x.strip() for x in wr.split("\n") if "g_r_" in x][-4:] == [
        'r = r + g_r_stopspr + "\\t";', 'r = r + g_r_minact + "\\t";', 'r = r + g_r_tp + "\\t";',
        'r = r + g_r_be + "\\n";']
    fr = sb["FinishTracked"]
    for kind in ('"stop"', '"break-even stop"', '"target"', '"time"', '"safety"'):
        assert kind in fr, kind
    for w in ("DEAL_REASON_SL", "DEAL_REASON_TP", "DEAL_REASON_EXPERT", "g_trk_be_time", "g_trk_fav", "g_trk_adv"):
        assert w in fr, w
    assert [n for n, b in bodies.items() if "TxtWrite(g_pos_h, r)" in b] == ["FinishTracked"]
    assert "FinishTracked(" in bodies["ManagePosition"] and "g_trk_exit_req = 2;" in bodies["ManagePosition"]
    assert "TrackStart(is_buy, g_pos_ticket, fill, sl, atr)" in te
    # deals.tsv is unchanged: 17 columns, still written by WriteDeals only
    assert read().count("DEALS_HEADER") >= 3
    # defaults: every new option is off, the guard is 2.0, the old behaviour is the default
    for name, val in (("InpAtrStopUsesBuffer", "true"), ("InpMinStopSpreads", "0.0"), ("InpBreakEvenAtrFrac", "0.0"),
                      ("InpBreakEvenR", "0.0"), ("InpBreakEvenLockPoints", "0"), ("InpTakeProfitAtrFrac", "0.0"),
                      ("InpTightStopAction", "TIGHT_SKIP"), ("InpMaxRiskOverrun", "2.0")):
        assert re.search(r"\b%s\s*=\s*%s;" % (name, re.escape(val)), src), name
    assert "skipped_risk_above_limit" in src and "skipped_stop_below_min_spreads" in src
    assert "skipped_insufficient_margin" in src
