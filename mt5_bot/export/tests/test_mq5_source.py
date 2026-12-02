# -*- coding: utf-8 -*-
"""Static checks of Mt5BotExport.mq5 (there is no MQL5 compiler in the test environment)."""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MQ5 = os.path.join(ROOT, "Mt5BotExport.mq5")
IDS = os.path.join(HERE, "mql5_doc_identifiers.txt")

FORBIDDEN = ["OrderSend", "OrderCheck", "CTrade", "ACCOUNT_LOGIN", "ACCOUNT_NAME", "ACCOUNT_BALANCE",
             "ACCOUNT_EQUITY", "ACCOUNT_PROFIT", "TERMINAL_DATA_PATH", "TERMINAL_COMMONDATA_PATH",
             "TERMINAL_PATH"]
ID_RE = re.compile(r"\b((?:SYMBOL|ACCOUNT|TERMINAL|SERIES|DEAL|FILE|COPY_TICKS|PERIOD|ORDER_TYPE|SEEK|CP)"
                   r"_[A-Z0-9_]+|INT_VALUE|INVALID_HANDLE)\b")


def read():
    with open(MQ5, encoding="utf-8") as f:
        return f.read()


def strip(src, keep_strings=False):
    """Remove comments (and string / char / datetime literal contents unless keep_strings)."""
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


def test_no_forbidden_words():
    src = read()
    for w in FORBIDDEN:
        assert w not in src, "forbidden word %s found" % w
    assert re.search(r"\bOrderCalcMargin\b", src) and re.search(r"\bOrderCalcProfit\b", src)


def test_no_include_class_or_template():
    code = strip(read())
    assert not re.search(r"#include", code)
    assert not re.search(r"\b(class|template|struct|virtual|new|delete)\b", code)
    assert "#property script_show_inputs" in code


def test_brackets_balanced_outside_strings_and_comments():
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


def test_every_function_has_balanced_body_and_known_entry():
    code = strip(read())
    assert len(re.findall(r"\bvoid\s+OnStart\s*\(\s*\)", code)) == 1
    assert code.count("{") == code.count("}")


def test_statements_end_properly():
    """Lexical typo guard: the last line of a statement (all brackets closed) must end with
    ';', '{', '}' or ',', or the statement must be a control header (if/for/while/else/enum) or a
    function header followed by '{'."""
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
        if s[-1] in ";{},=+-*/&|<>?:":
            continue
        if re.match(r"^(if|for|while|else|enum)\b", first) or s in ("{", "}", "};") \
                or re.match(r"^\w+\s*=\s*\d+$", s) or re.match(r"^[A-Z_0-9]+(,\s*[A-Z_0-9]+)*$", s):
            continue
        nxt = ""
        for later in lines[no:]:
            if later.strip():
                nxt = later.strip()
                break
        if nxt.startswith("{") and re.match(r"^(void|int|bool|string|long|ulong|datetime|double)\s+\w+\s*\(", first):
            continue
        raise AssertionError("line %d looks unterminated: %r" % (no, ln))
    assert depth == 0


def test_identifiers_are_documented():
    with open(IDS) as f:
        documented = set(x.strip() for x in f if x.strip())
    code = strip(read(), keep_strings=True)
    used = set(ID_RE.findall(code))
    assert used, "no identifiers found"
    missing = sorted(used - documented)
    assert not missing, "not in mql5_doc_identifiers.txt (verify against the MQL5 docs first): %s" % missing
    stale = sorted(documented - used)
    assert not stale, "listed but unused: %s" % stale


def test_no_path_or_private_value_written():
    src = read()
    # no call that returns a file system path
    assert "TerminalInfoString(TERMINAL_PATH" not in src
    for name in re.findall(r"TerminalInfoString\((\w+)\)", src):
        assert name in ("TERMINAL_COMPANY", "TERMINAL_NAME"), name
    for name in re.findall(r"AccountInfoString\((\w+)\)", src):
        assert name in ("ACCOUNT_SERVER", "ACCOUNT_COMPANY", "ACCOUNT_CURRENCY"), name
    for name in re.findall(r"AccountInfoDouble\((\w+)\)", src):
        assert name in ("ACCOUNT_MARGIN_SO_CALL", "ACCOUNT_MARGIN_SO_SO"), name
    ints = set(re.findall(r"AccountInfoInteger\((\w+)\)", src))
    assert ints == {"ACCOUNT_LEVERAGE", "ACCOUNT_TRADE_MODE", "ACCOUNT_MARGIN_MODE", "ACCOUNT_MARGIN_SO_MODE",
                    "ACCOUNT_LIMIT_ORDERS", "ACCOUNT_FIFO_CLOSE", "ACCOUNT_HEDGE_ALLOWED",
                    "ACCOUNT_CURRENCY_DIGITS", "ACCOUNT_TRADE_ALLOWED", "ACCOUNT_TRADE_EXPERT"}


def test_sealed_values_only_in_sealed_writers():
    """Bid/ask/last price properties may only be read inside the sealed writers or the cost code."""
    code = strip(read())
    funcs = re.split(r"\n(?=(?:void|bool|int|string|long|ulong|datetime|double)\s+\w+\s*\()", code)
    allowed = {"WriteSnapshot", "WriteCalcChecks"}
    for body in funcs:
        m = re.match(r"(?:void|bool|int|string|long|ulong|datetime|double)\s+(\w+)\s*\(", body)
        if not m:
            continue
        if re.search(r"SYMBOL_(BID|ASK|LAST)\b", body):
            assert m.group(1) in allowed, "%s reads a current price" % m.group(1)
    # file names written to the small folder never contain the snapshot tables
    assert 'PSmall("specs_snapshot' not in code and 'PSmall("calc_checks' not in code


def test_tsv_headers_match_spec_columns():
    src = read()
    inv = re.search(r'#define INV_HEADER "([^"]+)"', src).group(1).split("\\t")
    assert inv == ["symbol", "file_name", "tier", "tf", "status", "n_total", "n_presealed", "n_sealed",
                   "first_time", "first_time_text", "last_presealed_time", "last_presealed_time_text",
                   "bars_per_year", "largest_gap_s", "server_first_date_m1", "load_code", "load_seconds",
                   "n_blocks", "n_float_blocks", "dest_folder", "error"]
    assert len(inv) == 21 and "string cell[21];" in src
    sp = re.search(r'#define SPREAD_TICK_HEADER "([^"]+)"', src).group(1).split("\\t")
    assert sp == ["symbol", "weekday", "hour", "n_ticks", "n_days", "spread_min", "p25", "median", "p75",
                  "p90", "p99", "max", "mean_tickweighted", "mean_timeweighted", "point", "digits"]
    m1 = re.search(r'#define SPREAD_M1_HEADER "([^"]+)"', src).group(1).split("\\t")
    assert m1 == ["symbol", "year", "hour", "n_bars", "spread_min", "spread_median", "spread_mean",
                  "spread_p90", "spread_max"]
    assert "BARS_MAGIC      0x3142354D" in src
