# -*- coding: utf-8 -*-
"""Tests for the M1 short list export: static checks of Mt5BotExport.mq5 (no MQL5 compiler is available),
the collect command 5_collect_m1_for_upload.command (run with bash on a fake home tree) and the reader
m1files.py. Synthetic series exist only in pytest temporary folders."""
import calendar
import gzip
import hashlib
import os
import re
import shutil
import subprocess
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import barsbin  # noqa: E402
import m1files  # noqa: E402
from test_mq5_source import FORBIDDEN, ID_RE, IDS, read, strip  # noqa: E402

CMD = os.path.join(ROOT, "mac", "5_collect_m1_for_upload.command")
SHORT = ["Cocoa", "Coffee", "Cotton", "Sugar", "LDSugar", "XAUUSD", "XAGUSD", "SpotCrude", "SpotBrent",
         "NatGas", "US30", "US500", "NAS100", "GER40", "UK100"]


# ==============================================================================================
# static checks of the script text
# ==============================================================================================
def test_new_input_and_mode_present_with_defaults():
    src = read()
    assert re.search(r'^input string\s+InpOnlySymbols\s*=\s*"";\s*//.*Only these symbols.*Empty = all$', src, re.M)
    m = re.search(r"enum ENUM_EXPORT_MODE\s*\{(.*?)\};", src, re.S)
    body = re.sub(r"\s+", "", m.group(1))
    assert body == "QUICK_TEST=0,FULL_EXPORT=1,M1_SHORTLIST=2"
    # defaults of the old inputs are unchanged: the preset needs no other input to be touched
    assert re.search(r"input ENUM_EXPORT_MODE InpMode\s*=\s*QUICK_TEST;", src)
    assert re.search(r"input bool\s+InpWriteM1\s*=\s*false;", src)
    assert re.search(r"input bool\s+InpDoSpecs\s*=\s*true;", src)
    assert re.search(r"input bool\s+InpDoCoreBars\s*=\s*true;", src)
    assert re.search(r'#property version\s+"1\.20"', src)
    assert '#define SCRIPT_VERSION  "Mt5BotExport 1.2.0"' in src
    assert "1.2.0: mode M1_SHORTLIST" in src.split("#property")[0]


def test_short_list_constant_is_the_agreed_fifteen():
    src = read()
    m = re.search(r'#define M1_SHORTLIST_DEFAULT "([^"]+)"', src)
    assert m.group(1).split(",") == SHORT
    assert len(set(SHORT)) == 15


def test_m1_root_is_separate_and_only_chosen_in_m1_mode():
    code = strip(read(), keep_strings=True)
    assert '#define M1_ROOT         "mt5bot_export_m1"' in code
    roots = re.findall(r"g_root\s*=\s*([^;]+);", code)
    assert sorted(roots) == sorted(['""', '"mt5bot_export_quicktest"', "M1_ROOT", '"mt5bot_export"'])
    seg = re.search(r"if\(g_m1\)\s*g_root = M1_ROOT;\s*else\s*g_root = \"mt5bot_export\";", code)
    assert seg
    # no other literal path root anywhere: every file name is built from g_root
    lits = re.findall(r'"([^"]*mt5bot_export[^"]*)"', code)
    assert sorted(lits) == sorted(["mt5bot_export_m1", "mt5bot_export_quicktest", "mt5bot_export"])
    for fn in ("PSmall", "PSealed", "PState"):
        assert re.search(r"string %s\(const string name\)\s*\{\s*return g_root \+" % fn, code)
    assert re.search(r'string pre_final = g_root \+ "\\\\" \+ DIR_BULK', code)
    assert re.search(r'string sea_final = g_root \+ "\\\\" \+ DIR_SEALED', code)


def test_deletes_only_touch_paths_below_g_root():
    code = strip(read(), keep_strings=True)
    assert code.count("FileDelete(") == 1          # inside DeleteQuiet only
    args = set(re.findall(r"DeleteQuiet\(([^)]*)\)", code))
    args.discard("const string rel")          # the definition
    assert args <= {"pre_final", "pre_tmp", "sea_final", "sea_tmp"}, args
    assert "FolderDelete" not in code and "FolderClean" not in code


def test_m1_mode_runs_only_core_bars_stage_and_only_m1():
    code = strip(read(), keep_strings=True)
    for guard in ("InpDoSpecs && !g_m1 && !g_stop", "InpDoCoreCosts && !g_m1 && !g_stop",
                  "InpDoTickDepth && !g_m1 && !g_stop", "InpDoBulkBars && !g_m1 && !g_stop",
                  "InpDoBulkCosts && !g_m1 && !g_stop"):
        assert guard in code, guard
    assert "if(InpDoCoreBars && !g_stop)" in code
    assert "if(ti == 0 && !InpWriteM1 && !g_m1)" in code      # M1 files are written in M1 mode
    assert len(re.findall(r"if\(g_m1 && ti != 0\)\s*continue;", code)) == 3   # export loop, pending check, summary
    assert re.search(r"g_m1 = \(InpMode == M1_SHORTLIST\);", code)
    assert 'return "M1 SHORT LIST";' in code


def test_only_symbols_filter_applied_to_the_eligible_lists_before_the_tier_split():
    code = strip(read(), keep_strings=True)
    seg = re.search(r"g_bulk_n = 0;\s*for\(int i = 0; i < g_nsym; i\+\+\)(.*?)return true;", code, re.S).group(1)
    assert seg.index("SymbolWanted(g_sym[i])") < seg.index("g_custom[i] || g_disabled[i]") < seg.index("TIER_CORE")
    assert 'StringFind(g_only, "," + name + ",") >= 0' in code      # exact, case-sensitive
    assert "StringToUpper(" not in code[code.index("string NormList"):code.index("bool LoadSymbols")]
    # specs still cover every symbol: StageSpecs and its writers never use the eligible lists
    spec = code[code.index("void WriteSymbolsStatic"):code.index("void StageSpecs")]
    assert "g_core_list" not in spec and "SymbolWanted" not in spec


def test_result_text_in_plain_words_and_saved_in_summary():
    code = strip(read(), keep_strings=True)
    body = code[code.index("string M1ResultText"):code.index("void EndRun")]
    for words in ("M1 RESULT:", " symbols have M1 files in the folder", "This run wrote", " files with ",
                  " bars before the sealed date", "Folder: Common", "NOT DONE: "):
        assert words in body, words
    assert "g_m1_text = M1ResultText();" in code and "msg = msg + \" \" + g_m1_text;" in code
    assert "s = s + g_m1_text" in code


def test_no_forbidden_identifiers_and_every_identifier_documented():
    src = read()
    for w in FORBIDDEN:
        assert w not in src
    for w in ("OrderSend", "OrderCheck", "PositionModify", "PositionClose", "TradeRequest",
              "AccountInfoString(ACCOUNT_NAME", "ACCOUNT_LOGIN", "SendFTP", "SendMail", "WebRequest"):
        assert w not in src, w
    with open(IDS) as f:
        documented = set(x.strip() for x in f if x.strip())
    used = set(ID_RE.findall(strip(src, keep_strings=True)))
    assert used <= documented, sorted(used - documented)
    # no new constant outside the list: everything of the new code is a user symbol or an already used call
    new_code = strip(src)
    new_part = new_code[new_code.index("string TrimSpaces"):new_code.index("bool LoadSymbols")]
    new_part += new_code[new_code.index("void CheckOnlyList"):new_code.index("void EndRun")]
    assert not ID_RE.findall(new_part)
    calls = set(re.findall(r"\b([A-Z][A-Za-z0-9]+)\(", new_part))
    assert calls <= {"StringGetCharacter", "StringLen", "StringSubstr", "StringFind", "TrimSpaces", "NormList",
                     "IntegerToString", "AddWarning", "IsDone", "Clean", "IsoText", "M1ResultText", "SymbolWanted", "CheckOnlyList"}, calls


def test_m1_run_writes_no_account_or_path_values():
    src = read()
    new_part = src[src.index("string TrimSpaces"):src.index("bool LoadSymbols")]
    new_part += src[src.index("void CheckOnlyList"):src.index("void EndRun")]
    assert "Account" not in new_part and "TerminalInfo" not in new_part
    assert 'Folder: Common\\\\Files\\\\" + g_root' in src        # a relative folder name inside Common\Files, not a system path


# ==============================================================================================
# the collect command
# ==============================================================================================
def m1_arrays(years, per_year, seed, point=0.01, digits=2, base=1800.0):
    rng = np.random.RandomState(seed)
    t = np.concatenate([calendar.timegm((y, 1, 2, 0, 0, 0)) + 60 * np.arange(per_year) for y in years])
    n = len(t)
    c = np.round(base + np.cumsum(rng.randint(-30, 31, n)) * point, digits)
    o = np.concatenate([[c[0]], c[:-1]])
    return {"time": t, "open": o, "high": np.round(np.maximum(o, c) + rng.randint(0, 20, n) * point, digits),
            "low": np.round(np.minimum(o, c) - rng.randint(0, 20, n) * point, digits), "close": c,
            "tick_volume": rng.randint(1, 900, n), "spread": rng.randint(5, 60, n),
            "real_volume": np.zeros(n, dtype=np.int64)}


class M1World(object):
    def __init__(self, base):
        self.home = os.path.join(str(base), "fake home")
        self.support = os.path.join(self.home, "Library", "Application Support")
        self.files = os.path.join(self.support, "net.metaquotes.wine.metatrader5", "drive_c", "users",
                                  "crossover", "AppData", "Roaming", "MetaQuotes", "Terminal", "Common", "Files")
        self.repo = os.path.join(str(base), "my repos", "robertino-mt5-data")
        os.makedirs(os.path.join(self.repo, ".git"))
        self.out = os.path.join(self.files, "mt5bot_export_m1")
        self.full = os.path.join(self.files, "mt5bot_export")
        self.arrays = {}
        self.sealed_file = None
        for d in ("1_send_now_small", "3_keep_local", "4_SEALED_do_not_send", "state"):
            os.makedirs(os.path.join(self.out, d))
        for fn, txt in (("inventory_bars.tsv", "symbol\ttf\nXAUUSD\tM1\n"), ("export_log.txt", "log\n"),
                        ("summary.txt", "ok\n"), ("half.tsv.tmp", "partial")):
            with open(os.path.join(self.out, "1_send_now_small", fn), "w") as f:
                f.write(txt)
        os.makedirs(os.path.join(self.out, "3_keep_local", "bars", "M1"))
        # the owner's full export root, with its own M1 file that must never be picked up
        os.makedirs(os.path.join(self.full, "1_send_now_small"))
        os.makedirs(os.path.join(self.full, "3_keep_local", "bars", "M1"))
        barsbin.write_bars_bin(os.path.join(self.full, "3_keep_local", "bars", "M1", "OTHER.bars"),
                               m1_arrays([2020], 50, 99), 0.01, 2)
        # sealed M1 data (after the cut) that must never be touched
        sd = os.path.join(self.out, "4_SEALED_do_not_send", "bars", "M1")
        os.makedirs(sd)
        self.sealed_file = os.path.join(sd, "XAUUSD.bars")
        barsbin.write_bars_bin(self.sealed_file, m1_arrays([2026], 80, 77), 0.01, 2)
        with open(os.path.join(self.out, "4_SEALED_do_not_send", "README.txt"), "w") as f:
            f.write("sealed\n")

    def add(self, name, years, per_year, seed):
        p = os.path.join(self.out, "3_keep_local", "bars", "M1", name + ".bars")
        a = m1_arrays(years, per_year, seed)
        barsbin.write_bars_bin(p, a, 0.01, 2)
        self.arrays[name] = a
        return p

    def env(self, extra=None):
        e = dict(os.environ)
        e["HOME"] = self.home
        e.pop("MT5BOT_REPO", None)
        e["MT5BOT_SEARCH_ROOTS"] = self.support
        e["MT5BOT_REPO"] = self.repo
        if extra:
            e.update(extra)
        return e

    def run(self, extra=None):
        return subprocess.run(["bash", CMD], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, env=self.env(extra),
                              cwd=os.path.dirname(self.home), timeout=300)

    @property
    def dst(self):
        return os.path.join(self.repo, "mt5bot_export_m1")


@pytest.fixture
def world(tmp_path):
    return M1World(tmp_path)


def tree_snapshot(root):
    snap = {}
    for dp, _, fns in os.walk(root):
        for fn in fns:
            p = os.path.join(dp, fn)
            with open(p, "rb") as f:
                snap[os.path.relpath(p, root)] = (hashlib.sha256(f.read()).hexdigest(), os.stat(p).st_mtime_ns)
    return snap


def same(got, arrays):
    for k in ("time", "open", "high", "low", "close", "tick_volume", "spread", "real_volume"):
        assert np.array_equal(got[k], np.asarray(arrays[k]).astype(got[k].dtype)), k


def manifest_rows(dst):
    with open(os.path.join(dst, "manifest_sha256.tsv")) as f:
        lines = f.read().split("\n")
    assert lines[0] == "path\tbytes\tsha256\tstaged"
    return [ln.split("\t") for ln in lines[1:] if ln]


def test_command_is_executable_bash3_clean_and_syntax_ok():
    assert os.access(CMD, os.X_OK)
    txt = open(CMD).read()
    assert txt.split("\n")[0] == "#!/bin/bash"
    assert 'cd "$(dirname "$0")"' in "\n".join(txt.split("\n")[:20])
    assert "Press any key to close" in txt and "Commit to main" in txt and "Push origin" in txt
    assert subprocess.run(["bash", "-n", CMD], capture_output=True).returncode == 0
    for pat in (r"declare\s+-A", r"\bmapfile\b", r"\breadarray\b", r"\$\{[A-Za-z_0-9]+,,", r"\$\{[A-Za-z_0-9]+\^\^",
                r"\|&", r"&>>", r"\bcoproc\b", r"local\s+-n\b", r"\breadlink\s+-f", r"\brealpath\b",
                r"\bgrep\s+-P", r"sed\s+-r", r"find\b.*-printf", r"date\s+-d"):
        assert not re.search(pat, txt), pat
    if shutil.which("shellcheck"):
        r = subprocess.run(["shellcheck", "-s", "bash", CMD], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout


def test_command_text_never_reads_the_sealed_folder():
    """The sealed folder name may only appear in comments, in echo texts, and in guards that REFUSE."""
    for no, ln in enumerate(open(CMD).read().split("\n"), 1):
        if "SEALED" not in ln:
            continue
        s = ln.strip()
        ok = (s.startswith("#") or s.startswith("echo ") or s.startswith("*4_SEALED") or "-name" in s and "-type d" in s
              or "-name '*SEALED*'" in s)
        assert ok, "line %d uses the sealed folder name in code: %r" % (no, ln)
    txt = open(CMD).read()
    for bad in (r"find\s+\"?\$SRC\"?\s", r"\$SRC/4_", r"cp\b[^\n]*SEALED", r"gzip\b[^\n]*SEALED"):
        assert not re.search(bad, txt), bad
    # the only places that read the source folder
    assert 'find "$SMALL_SRC"' in txt and 'find "$M1_SRC"' in txt


def test_round_trip_collect_reader_with_manifest(world):
    for i, name in enumerate(("XAUUSD", "US30", "NAS100")):
        world.add(name, [2018, 2019, 2024, 2025], 700, i + 1)
    snap_sealed = tree_snapshot(os.path.join(world.out, "4_SEALED_do_not_send"))
    r = world.run()
    assert r.returncode == 0, r.stdout
    assert "DONE" in r.stdout and "Nothing sealed was read or copied" in r.stdout
    assert "M1 symbols collected: 3" in r.stdout and "Commit to main" in r.stdout and "Push origin" in r.stdout
    assert "NOTE: these names of the standard short list have no M1 file:" in r.stdout and "Cocoa" in r.stdout
    dst = world.dst
    # small files, no tmp
    assert open(os.path.join(dst, "small", "inventory_bars.tsv")).read().startswith("symbol")
    assert not os.path.exists(os.path.join(dst, "small", "half.tsv.tmp"))
    assert sorted(m1files.list_m1_symbols(dst)) == ["NAS100", "US30", "XAUUSD"]
    for name, arrays in world.arrays.items():
        got = m1files.load_m1(dst, name)
        same(got, arrays)
        assert got["meta"]["parts"] == 1 and got["meta"]["blocks"] == 4
        raw = barsbin.load_bars_bin(os.path.join(world.out, "3_keep_local", "bars", "M1", name + ".bars"))
        same(got, raw)
    assert m1files.verify_manifest(dst, check_small=True) == []
    rows = manifest_rows(dst)
    assert {r_[0] for r_ in rows} >= {"3_keep_local/bars/M1/XAUUSD.bars", "1_send_now_small/export_log.txt"}
    for p, size, sha, staged in rows:
        assert "SEALED" not in p and "SEALED" not in staged and "OTHER" not in p
    # nothing of the sealed folder or the full export root anywhere in the repository
    sealed_sha = hashlib.sha256(open(world.sealed_file, "rb").read()).hexdigest()
    for dp, dn, fns in os.walk(world.repo):
        if ".git" in dp.split(os.sep):
            continue
        assert not [d for d in dn if "SEALED" in d or d == "3_keep_local"]
        for fn in fns:
            assert "OTHER" not in fn and "SEALED" not in fn
            full = os.path.join(dp, fn)
            data = gzip.open(full).read() if full.endswith(".gz") else open(full, "rb").read()
            assert hashlib.sha256(data).hexdigest() != sealed_sha
    # the sealed folder was not modified in any way (content and mtime)
    assert tree_snapshot(os.path.join(world.out, "4_SEALED_do_not_send")) == snap_sealed


def test_sealed_symlink_is_refused_and_nothing_staged(world):
    world.add("XAUUSD", [2020], 300, 1)
    m1 = os.path.join(world.out, "3_keep_local", "bars", "M1")
    shutil.rmtree(m1)
    os.symlink(os.path.join(world.out, "4_SEALED_do_not_send", "bars", "M1"), m1)
    r = world.run()
    assert r.returncode == 1 and "PROBLEM" in r.stdout and "sealed" in r.stdout.lower()
    assert not os.path.exists(os.path.join(world.dst, "local"))
    assert not os.path.exists(os.path.join(world.dst, "manifest_sha256.tsv"))


@pytest.mark.skipif(os.name != "posix" or os.geteuid() == 0, reason="needs a non-root user to make a folder unreadable")
def test_command_succeeds_with_unreadable_sealed_folder(world):
    world.add("XAUUSD", [2020], 300, 1)
    sealed = os.path.join(world.out, "4_SEALED_do_not_send")
    os.chmod(sealed, 0)
    try:
        r = world.run()
    finally:
        os.chmod(sealed, 0o755)
    assert r.returncode == 0, r.stdout


def test_nothing_found_and_no_repository_messages(world, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    r = world.run({"MT5BOT_SEARCH_ROOTS": str(empty)})
    assert r.returncode == 1 and "PROBLEM: nothing to collect" in r.stdout
    r = world.run({"MT5BOT_REPO": str(tmp_path / "no such repo"), "HOME": str(tmp_path / "nohome")})
    assert r.returncode == 1 and "Clone Repository" in r.stdout


def test_only_the_m1_root_is_used_not_the_full_export(world):
    world.add("XAUUSD", [2020], 100, 1)
    r = world.run()
    assert r.returncode == 0
    assert not os.path.exists(os.path.join(world.repo, "mt5bot_export"))
    assert "OTHER" not in os.listdir(m1files.m1_dir(world.dst))[0]


def test_big_file_is_split_at_block_boundaries_and_reassembled(world):
    years = [2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]
    world.add("XAUUSD", years, 2500, 5)
    world.add("SMALLONE", [2024], 20, 6)
    whole_gz = len(gzip.compress(open(os.path.join(world.out, "3_keep_local", "bars", "M1", "XAUUSD.bars"),
                                      "rb").read(), 6))
    split_at = whole_gz // 3
    r = world.run({"M1_SPLIT_AT": str(split_at), "M1_MAX_BYTES": str(whole_gz)})
    assert r.returncode == 0, r.stdout
    assert "was split into" in r.stdout and "Symbols split into parts: 1" in r.stdout
    d = m1files.m1_dir(world.dst)
    names = sorted(os.listdir(d))
    parts = [n for n in names if n.startswith("XAUUSD.part")]
    assert len(parts) >= 3 and "XAUUSD.bars.gz" not in names and "SMALLONE.bars.gz" in names
    assert parts == ["XAUUSD.part%02d.bars.gz" % (i + 1) for i in range(len(parts))]
    # each part is a valid sequence of whole year blocks on its own and below the limit
    total_blocks = 0
    for n in parts:
        one = barsbin.load_bars_bin(os.path.join(d, n))
        total_blocks += one["meta"]["blocks"]
        assert os.path.getsize(os.path.join(d, n)) <= whole_gz
    assert total_blocks == len(years)
    got = m1files.load_m1(world.dst, "XAUUSD")
    same(got, world.arrays["XAUUSD"])
    assert got["meta"]["parts"] == len(parts) and got["meta"]["blocks"] == len(years)
    same(m1files.load_m1(world.dst, "SMALLONE"), world.arrays["SMALLONE"])
    assert m1files.verify_manifest(world.dst) == []
    row = [r_ for r_ in manifest_rows(world.dst) if r_[0].endswith("XAUUSD.bars")][0]
    assert row[3].count(";") == len(parts) - 1
    # a second run changes nothing
    before = {n: open(os.path.join(d, n), "rb").read() for n in os.listdir(d)}
    r2 = world.run({"M1_SPLIT_AT": str(split_at), "M1_MAX_BYTES": str(whole_gz)})
    assert r2.returncode == 0 and "Already up to date from an earlier run: 2" in r2.stdout
    assert {n: open(os.path.join(d, n), "rb").read() for n in os.listdir(d)} == before


def test_stale_parts_are_replaced_when_the_file_becomes_small_again(world):
    p = world.add("XAUUSD", [2017, 2018, 2019, 2020, 2021], 2500, 5)
    gz = len(gzip.compress(open(p, "rb").read(), 6))
    r = world.run({"M1_SPLIT_AT": str(gz // 3)})
    assert r.returncode == 0 and any(".part" in n for n in os.listdir(m1files.m1_dir(world.dst)))
    new = world.add("XAUUSD", [2024], 30, 8)
    os.utime(new, (os.stat(new).st_atime, os.stat(new).st_mtime + 100))
    r = world.run({"M1_SPLIT_AT": str(gz // 3)})
    assert r.returncode == 0, r.stdout
    assert os.listdir(m1files.m1_dir(world.dst)) == ["XAUUSD.bars.gz"]
    same(m1files.load_m1(world.dst, "XAUUSD"), world.arrays["XAUUSD"])


def test_refuses_when_parts_cannot_get_under_the_hard_limit(world):
    world.add("XAUUSD", [2020, 2021], 2500, 5)
    r = world.run({"M1_SPLIT_AT": "5000", "M1_MAX_BYTES": "6000"})
    assert r.returncode == 1 and "REFUSED" in r.stdout and "PROBLEM" in r.stdout
    assert not any(n.endswith(".gz") for n in os.listdir(m1files.m1_dir(world.dst)))


def test_manifest_is_extended_not_replaced(world):
    world.add("XAUUSD", [2020], 100, 1)
    world.add("US30", [2020], 100, 2)
    assert world.run().returncode == 0
    os.remove(os.path.join(world.out, "3_keep_local", "bars", "M1", "US30.bars"))
    world.add("NAS100", [2021], 100, 3)
    r = world.run()
    assert r.returncode == 0, r.stdout
    paths = [r_[0] for r_ in manifest_rows(world.dst)]
    assert paths == sorted(paths)
    for n in ("XAUUSD", "US30", "NAS100"):
        assert "3_keep_local/bars/M1/%s.bars" % n in paths
    assert len(paths) == len(set(paths))
    assert m1files.verify_manifest(world.dst) == []      # US30 still staged from the first run


# ==============================================================================================
# reader and validator
# ==============================================================================================
def test_reader_validates_sealed_minutes_negative_and_empty(tmp_path):
    d = tmp_path / "r" / "local" / "bars" / "M1"
    d.mkdir(parents=True)
    root = str(tmp_path / "r")
    ok = m1_arrays([2024], 100, 1)
    barsbin.write_bars_bin(str(d / "A.bars.gz"), ok, 0.01, 2)
    out = m1files.load_m1(root, "A")
    assert out["meta"]["n"] == 100 and m1files.validate_m1(out)
    # a bar at the sealed date
    late = m1_arrays([2025], 100, 1)
    late["time"] = late["time"] + (m1files.SEALED_FROM - late["time"][0])
    barsbin.write_bars_bin(str(d / "B.bars.gz"), late, 0.01, 2)
    with pytest.raises(ValueError, match="sealed"):
        m1files.load_m1(root, "B")
    assert m1files.SEALED_FROM == 1764547200
    # one second before the cut is allowed, exactly the cut is not
    edge = m1_arrays([2025], 3, 1)
    edge["time"] = np.array([m1files.SEALED_FROM - 180, m1files.SEALED_FROM - 120, m1files.SEALED_FROM - 60])
    barsbin.write_bars_bin(str(d / "C.bars.gz"), edge, 0.01, 2)
    assert m1files.load_m1(root, "C")["meta"]["n"] == 3
    edge["time"][2] = m1files.SEALED_FROM
    barsbin.write_bars_bin(str(d / "D.bars.gz"), edge, 0.01, 2)
    with pytest.raises(ValueError, match="sealed"):
        m1files.load_m1(root, "D")
    # not whole minutes
    odd = m1_arrays([2024], 10, 2)
    odd["time"] = odd["time"] + 7
    barsbin.write_bars_bin(str(d / "E.bars.gz"), odd, 0.01, 2)
    with pytest.raises(ValueError, match="minute"):
        m1files.load_m1(root, "E")
    # negative spread
    neg = m1_arrays([2024], 10, 3)
    neg["spread"][3] = -4
    barsbin.write_bars_bin(str(d / "F.bars.gz"), neg, 0.01, 2)
    with pytest.raises(ValueError, match="spread"):
        m1files.load_m1(root, "F")
    with pytest.raises(FileNotFoundError):
        m1files.load_m1(root, "NOPE")


def test_reader_rejects_bad_structure_high_low_and_time_order(tmp_path):
    d = tmp_path / "r" / "local" / "bars" / "M1"
    d.mkdir(parents=True)
    root = str(tmp_path / "r")
    a = m1_arrays([2024], 50, 4)
    good = str(d / "G.bars")
    barsbin.write_bars_bin(good, a, 0.01, 2)
    raw = open(good, "rb").read()
    bad = bytearray(raw)
    bad[0] ^= 0xFF
    open(str(d / "H.bars"), "wb").write(bytes(bad))
    with pytest.raises(ValueError, match="magic"):
        m1files.load_m1(root, "H")
    open(str(d / "I.bars"), "wb").write(raw[:-5])
    with pytest.raises(ValueError, match="truncated"):
        m1files.load_m1(root, "I")
    hl = dict(a)
    hl["high"] = hl["high"].copy()
    hl["high"][10] = hl["low"][10] - 1.0
    barsbin.write_bars_bin(str(d / "J.bars"), hl, 0.01, 2)
    with pytest.raises(ValueError, match="OHLC"):
        m1files.load_m1(root, "J")
    tt = dict(a)
    tt["time"] = tt["time"].copy()
    tt["time"][5] = tt["time"][4]
    barsbin.write_bars_bin(str(d / "K.bars"), tt, 0.01, 2)
    with pytest.raises(ValueError, match="increasing"):
        m1files.load_m1(root, "K")


def split_file(path, out_prefix, nparts):
    """Python reference of the cut done by the .command: whole blocks only."""
    buf = open(path, "rb").read()
    off, blocks = 0, []
    while off < len(buf):
        _, enc, n, _, _ = barsbin.HEADER.unpack_from(buf, off)
        size = barsbin.HEADER.size + n * (44 if enc == 1 else 60)
        blocks.append(buf[off:off + size])
        off += size
    assert off == len(buf)
    per = -(-len(blocks) // nparts)
    names = []
    for i in range(0, len(blocks), per):
        nm = "%s.part%02d.bars.gz" % (out_prefix, i // per + 1)
        with gzip.open(nm, "wb") as f:
            f.write(b"".join(blocks[i:i + per]))
        names.append(nm)
    return names


def test_reader_part_handling_gaps_duplicates_and_overlaps(tmp_path):
    d = tmp_path / "r" / "local" / "bars" / "M1"
    d.mkdir(parents=True)
    root = str(tmp_path / "r")
    a = m1_arrays([2019, 2020, 2021, 2022], 200, 7)
    whole = str(tmp_path / "W.bars")
    barsbin.write_bars_bin(whole, a, 0.01, 2)
    names = split_file(whole, str(d / "W"), 4)
    assert len(names) == 4
    got = m1files.load_m1(root, "W")
    same(got, a)
    assert got["meta"]["parts"] == 4 and got["meta"]["blocks"] == 4
    assert m1files.list_m1_symbols(root) == ["W"]
    # gap in numbering
    os.rename(names[1], str(d / "W.part07.bars.gz"))
    with pytest.raises(ValueError, match="without gaps"):
        m1files.load_m1(root, "W")
    os.rename(str(d / "W.part07.bars.gz"), names[1])
    # a stale whole file next to parts
    shutil.copy(whole, str(d / "W.bars"))
    with pytest.raises(ValueError, match="both a whole file and parts"):
        m1files.load_m1(root, "W")
    os.remove(str(d / "W.bars"))
    # parts in the wrong order overlap in time
    a1, a2 = names[0], names[1]
    tmp = str(d / "swap")
    os.rename(a1, tmp)
    os.rename(a2, a1)
    os.rename(tmp, a2)
    with pytest.raises(ValueError, match="does not increase"):
        m1files.load_m1(root, "W")


def test_verify_manifest_detects_tampering_and_sealed_rows(world):
    world.add("XAUUSD", [2020, 2021], 200, 1)
    assert world.run().returncode == 0
    assert m1files.verify_manifest(world.dst) == []
    gz = os.path.join(m1files.m1_dir(world.dst), "XAUUSD.bars.gz")
    raw = bytearray(gzip.open(gz).read())
    raw[-3] ^= 1
    with gzip.open(gz, "wb") as f:
        f.write(bytes(raw))
    probs = m1files.verify_manifest(world.dst)
    assert len(probs) == 1 and "differ" in probs[0]
    mf = os.path.join(world.dst, "manifest_sha256.tsv")
    with open(mf, "a") as f:
        f.write("4_SEALED_do_not_send/bars/M1/XAUUSD.bars\t1\tabc\tlocal/bars/M1/XAUUSD.bars.gz\n")
    assert any("sealed" in p for p in m1files.verify_manifest(world.dst))
