# -*- coding: utf-8 -*-
"""Static text checks of Mt5BotDev2.mq5 (no MQL5 compiler here: these catch typos, unbalanced brackets and
structural safety rules only; they do NOT prove that the file compiles)."""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
MQ5 = os.path.join(os.path.dirname(HERE), "Mt5BotDev2.mq5")

JOURNAL_COLUMNS = ["signal_bar_open_time", "entry_time", "entry_price", "dist", "atr", "yhat1_k", "yhat2_k",
                   "stop_moved", "stop_moved_bar_open_time", "exit_time", "exit_price", "exit_reason", "volume",
                   "profit", "swap", "commission", "balance_after"]

DEFAULTS = {
    "InpBandwidth": ("double", "16.0"), "InpRelWeight": ("double", "8.0"), "InpStartBar": ("int", "25"),
    "InpLag": ("int", "2"), "InpAtrLen": ("int", "14"), "InpAtrHistoryBars": ("int", "2000"),
    "InpStopMult": ("double", "1.5"), "InpTriggerR": ("double", "1.0"), "InpLockR": ("double", "0.5"),
    "InpRiskPercent": ("double", "0.5"), "InpFixedLots": ("double", "0.0"),
    "InpBlockMidnight": ("bool", "true"), "InpBlockFriday23": ("bool", "true"),
    "InpMagic": ("long", "20261210"), "InpAllowRealAccount": ("bool", "false"),
    "InpAllowOtherSymbol": ("bool", "false"), "InpJournalName": ("string", '"Mt5BotDev2_trades.csv"'),
}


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


def code(keep=False):
    c = strip(read(), keep)
    return "\n".join("" if ln.lstrip().startswith("#") else ln for ln in c.split("\n"))


def split_top(c):
    """(functions, global_text); functions = list of (name, header, body)."""
    funcs, glob = [], []
    depth = head_start = body_start = 0
    header = ""
    for i, ch in enumerate(c):
        if ch == "{":
            if depth == 0:
                header = c[head_start:i]
                body_start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            assert depth >= 0, "unbalanced } at offset %d" % i
            if depth == 0:
                m = re.search(r"(\w+)\s*\(", header.strip())
                assert m, "cannot read function header %r" % header
                funcs.append((m.group(1), header.strip(), c[body_start:i + 1]))
                head_start = i + 1
        elif ch == ";" and depth == 0:
            glob.append(c[head_start:i + 1])
            head_start = i + 1
    assert depth == 0
    return funcs, "\n".join(glob)


def body_of(name, keep=False):
    return [b for n, _, b in split_top(code(keep))[0] if n == name][0]


def test_ascii_header_and_no_includes():
    src = read()
    src.encode("ascii")
    assert "DEV-2 V2 (library/exact/DEV2.md): USDJPY H1 buys; Strategy Tester" in src
    assert "or demo only unless InpAllowRealAccount" in src
    assert "#include" not in strip(src)
    assert not re.search(r"\b(class|struct|template|import)\b", strip(src))


def test_brackets_balanced_overall_and_per_function():
    c = strip(read())
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    line = 1
    for ch in c:
        if ch == "\n":
            line += 1
        if ch in "([{":
            stack.append((ch, line))
        elif ch in ")]}":
            assert stack, "unbalanced %s at line %d" % (ch, line)
            op, ol = stack.pop()
            assert op == pairs[ch], "%s at line %d closes %s from line %d" % (ch, line, op, ol)
    assert not stack, "unclosed %s" % (stack[-1],)
    funcs, _ = split_top(code())
    assert len(funcs) >= 20
    for name, header, body in funcs:
        for a, b in ("{}", "()", "[]"):
            assert body.count(a) == body.count(b), name
        assert header.count("(") == header.count(")"), name


def test_functions_defined_before_use_and_event_handlers_present():
    funcs, _ = split_top(code())
    names = [n for n, _, _ in funcs]
    assert len(names) == len(set(names)), "a function is defined twice"
    for h in ("OnInit", "OnTick", "OnDeinit"):
        assert h in names
    handlers = {"OnInit", "OnTick", "OnDeinit"}
    for idx, (name, header, body) in enumerate(funcs):
        for call in set(re.findall(r"(?<![\w.])([A-Za-z_]\w*)\s*\(", body)):
            if call in names:
                assert names.index(call) < idx or call == name, "%s calls %s defined later" % (name, call)
    called = set()
    for _, _, body in funcs:
        called |= set(re.findall(r"(?<![\w.])([A-Za-z_]\w*)\s*\(", body))
    for n in names:
        if n not in handlers:
            assert n in called, "function %s is never called" % n


def test_exactly_one_ordersend_in_guarded_function():
    c = code()
    assert len(re.findall(r"\bOrderSend\s*\(", c)) == 1
    funcs, _ = split_top(c)
    assert [n for n, _, b in funcs if re.search(r"\bOrderSend\s*\(", b)] == ["EASend"]
    body = body_of("EASend")
    guard = re.search(r"if\s*\(\s*!\s*TradingAllowed\s*\(\s*\)\s*\)\s*\{[^}]*return\s+false\s*;", body)
    assert guard and guard.start() < body.index("OrderSend")
    assert set(re.findall(r"\bTRADE_ACTION_\w+", c)) == {"TRADE_ACTION_DEAL", "TRADE_ACTION_SLTP"}
    assert not re.search(r"\bORDER_TYPE_(BUY|SELL)_(LIMIT|STOP)", c)
    assert "MAX_RETRIES" in body and "TRADE_RETCODE_REQUOTE" in body and "TRADE_RETCODE_PRICE_CHANGED" in body
    assert re.search(r"#define\s+MAX_RETRIES\s+3\b", read())


def test_real_account_guard_present_and_default_false():
    src = read()
    assert re.search(r"input\s+bool\s+InpAllowRealAccount\s*=\s*false\s*;", src)
    assert re.search(r"input\s+bool\s+InpAllowOtherSymbol\s*=\s*false\s*;", src)
    ta = body_of("TradingAllowed")
    assert "ACCOUNT_TRADE_MODE_REAL" in ta and "InpAllowRealAccount" in ta
    assert ta.rstrip().endswith("return true;\n  }")
    assert ta.count("return false;") == 1
    init = body_of("OnInit", True)
    first = re.search(r"if\s*\(\s*!\s*TradingAllowed\s*\(\s*\)\s*\)\s*\{[^}]*return\s+INIT_FAILED\s*;", init)
    assert first and first.start() < 40, "the real-account check must be the first thing OnInit does"
    assert 'StringFind(_Symbol, "USDJPY") != 0 && !InpAllowOtherSymbol' in init
    assert "_Period != PERIOD_H1" in init
    # the check on the order function and the one in OnInit are the only uses of the real-account constant
    assert code().count("ACCOUNT_TRADE_MODE_REAL") == 1


def test_inputs_and_defaults():
    src = strip(read(), keep_strings=True)
    found = {}
    for m in re.finditer(r"^\s*input\s+(\w+)\s+(Inp\w+)\s*=\s*([^;]+?)\s*;", src, re.M):
        found[m.group(2)] = (m.group(1), m.group(3))
    for name, (typ, val) in DEFAULTS.items():
        assert name in found, name
        assert found[name] == (typ, val), (name, found[name])
    assert set(found) == set(DEFAULTS), set(found) ^ set(DEFAULTS)


def test_input_validation_in_oninit():
    init = body_of("OnInit")
    for frag in ("InpLockR < 0.0", "InpLockR >= InpTriggerR", "InpBandwidth - (double)InpLag <= 0.0"):
        assert frag in init, frag


def test_no_builtin_atr_and_wilder_atr_present():
    c = code()
    assert not re.search(r"\biATR\s*\(", c)
    assert not re.search(r"\biMA\s*\(|\biCustom\s*\(|\bCopyBuffer\s*\(", c)
    w = body_of("WilderAtr")
    assert "(double)(len - 1) * atr" in w and "seed / (double)len" in w


def test_nw_rqk_weight_loop_present():
    b = body_of("BuildWeights")
    assert re.search(r"for\s*\(\s*int\s+i\s*=\s*0\s*;\s*i\s*<=\s*top\s*;\s*i\+\+\s*\)", b)
    assert "MathPow(1.0 + ((double)i * (double)i) / (bw * bw * 2.0 * rw), -rw)" in b
    assert "sum += wi;" in b
    y = body_of("Yhat")
    assert "num += x * w[i];" in y and "c[t - i]" in y and "num / wsum" in y
    init = body_of("OnInit")
    assert "g_top = 1 + InpStartBar;" in init
    assert "BuildWeights(InpBandwidth - (double)InpLag" in init
    nb = body_of("OnNewBar")
    assert "bull = (a2 > a1 && b2 <= b1);" in nb and "bear = (a2 < a1 && b2 >= b1);" in nb


def test_journal_columns_equal_spec_list():
    m = re.search(r'#define\s+JOURNAL_HEADER\s+"([^"]*)"', read())
    assert m
    assert m.group(1).split(",") == JOURNAL_COLUMNS
    assert m.group(1) == ",".join(JOURNAL_COLUMNS)
    fin = body_of("FinalizeTrade", True)
    # the row has as many fields as the header: 16 separators written as "," in the row builder
    assert fin.count('+ "," +') + fin.count('"," +') >= 16
    assert "FILE_COMMON" in code() or "FILE_COMMON" in strip(read())
    for w in ("cross_under", "gap_close_on_move", "moved_stop"):
        assert w in read()
    assert "DEAL_REASON_SL" in fin and "DEAL_REASON_EXPERT" in fin


def test_no_shift_zero_reads_in_decision_code():
    c = code()
    # no price-by-shift functions at all (CopyRates with start_pos >= 1 is used)
    assert not re.search(r"\bi(Open|High|Low|Close|Volume)\s*\(", c)
    # iTime(...) only with shift 0 in OnTick (bar detection) or shift 1 in ManageStopMove
    funcs, _ = split_top(c)
    for name, _, body in funcs:
        for m in re.finditer(r"\biTime\s*\(([^)]*)\)", body):
            shift = m.group(1).split(",")[-1].strip()
            if shift == "0":
                assert name == "OnTick", name
            else:
                assert shift in ("1", "shift"), (name, shift)
    # CopyRates: count-form has start_pos 1; the datetime form passes variables, never a literal 0
    for m in re.finditer(r"\bCopyRates\s*\(([^)]*)\)", c):
        args = [a.strip() for a in m.group(1).split(",")]
        assert len(args) == 5
        assert args[2] != "0" and args[3] != "0"
    nb = body_of("OnNewBar")
    assert "CopyRates(_Symbol, PERIOD_H1, 1, want, r)" in nb
    assert not re.search(r"\br\[\s*0\s*\]\s*\.\s*(close|high|low)", nb)
    # decisions use the last element of the oldest-first array = shift 1
    assert "r[n - 1].time" in nb


def test_new_bar_detection_by_bar_open_time():
    t = body_of("OnTick")
    assert "iTime(_Symbol, PERIOD_H1, 0)" in t and "bt0 == g_last_bar" in t


def test_stop_move_rules_text():
    m = body_of("ManageStopMove", True)
    assert "g_fill + InpTriggerR * g_dist" in m and "g_fill + InpLockR * g_dist" in m
    assert "bid <= new_sl" in m and "SYMBOL_TRADE_STOPS_LEVEL" in m
    assert "SEND_MODIFY" in m and "gap_close_on_move" in m


def test_sizing_text():
    s = body_of("SizeVolume")
    for w in ("SYMBOL_TRADE_TICK_SIZE", "SYMBOL_TRADE_TICK_VALUE", "SYMBOL_VOLUME_STEP", "SYMBOL_VOLUME_MAX",
              "SYMBOL_VOLUME_MIN", "MathFloor"):
        assert w in s
    e = body_of("TryEnter", True)
    assert "skipped_volume_below_min" in e and "OrderCalcMargin" in e
    assert '"DEV2 d="' in e


def test_restart_recovery_uses_globalvariables_and_comment():
    a = body_of("AdoptPosition", True)
    assert "GVRead" in a and "POSITION_COMMENT" in a and 'StringFind(cm, "d=")' in a
    assert "GlobalVariableSet" in body_of("GVStoreAll")
    assert "FindPosition()" in body_of("OnInit") and "AdoptPosition" in body_of("OnInit")
