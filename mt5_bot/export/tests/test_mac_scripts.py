# -*- coding: utf-8 -*-
"""Tests for the macOS helper scripts, run with bash against a fake home tree (paths with spaces)."""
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
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import barsbin  # noqa: E402

MAC = os.path.join(ROOT, "mac")
INSTALL = os.path.join(MAC, "1_install_script_into_mt5.command")
COLLECT = os.path.join(MAC, "2_collect_for_upload.command")
MQ5 = os.path.join(ROOT, "Mt5BotExport.mq5")
OLD = 1_600_000_000       # an old mtime so that gz files written "now" are newer


def bars_arrays(seed, n=300, point=0.00001, digits=5):
    rng = np.random.RandomState(seed)
    t = 1546300800 + 3600 * np.arange(n)
    c = np.round(1.1 + np.cumsum(rng.randint(-5, 6, n)) * point, digits)
    o = np.concatenate([[c[0]], c[:-1]])
    return {"time": t, "open": o, "high": np.round(np.maximum(o, c) + 2 * point, digits),
            "low": np.round(np.minimum(o, c) - 3 * point, digits), "close": c,
            "tick_volume": rng.randint(1, 500, n), "spread": rng.randint(0, 30, n),
            "real_volume": np.zeros(n, dtype=np.int64)}


class World(object):
    def __init__(self, base):
        self.home = os.path.join(str(base), "fake home")
        self.support = os.path.join(self.home, "Library", "Application Support")
        self.wine = os.path.join(self.home, ".wine")
        self.scripts = [
            os.path.join(self.support, "net.metaquotes.wine.metatrader5", "drive_c", "Program Files",
                         "MetaTrader 5", "MQL5", "Scripts"),
            os.path.join(self.wine, "drive_c", "Program Files", "MetaTrader 5 B", "MQL5", "Scripts"),
        ]
        for s in self.scripts:
            os.makedirs(s)
        files = os.path.join(self.support, "net.metaquotes.wine.metatrader5", "drive_c", "users",
                             "crossover", "AppData", "Roaming", "MetaQuotes", "Terminal", "Common", "Files")
        self.files = files
        self.repo = os.path.join(str(base), "my repos", "robertino-mt5-data")
        os.makedirs(os.path.join(self.repo, ".git"))
        self.bars = {}                      # relative path -> arrays
        for name in ("mt5bot_export", "mt5bot_export_quicktest"):
            self.make_output(name)

    def make_output(self, name):
        out = os.path.join(self.files, name)
        for d in ("1_send_now_small", "2_send_bulk", "3_keep_local", "4_SEALED_do_not_send", "state"):
            os.makedirs(os.path.join(out, d))
        small = os.path.join(out, "1_send_now_small")
        for fn, txt in (("inventory_bars.tsv", "symbol\ttf\nEURUSD\tM15\n"), ("summary.txt", "ok\n"),
                        ("export_log.txt", "log\n"), ("account.tsv", "key\tvalue\n"),
                        ("half_written.tsv.tmp", "partial")):
            with open(os.path.join(small, fn), "w") as f:
                f.write(txt)
        layout = [("2_send_bulk", "M15", "EURUSD", 1), ("2_send_bulk", "H1", "AAPL.US", 2),
                  ("2_send_bulk", "D1", "AAPL.US", 3), ("3_keep_local", "M1", "EURUSD", 4),
                  ("3_keep_local", "M5", "EURUSD", 5), ("4_SEALED_do_not_send", "H1", "EURUSD", 6)]
        for folder, tf, sym, seed in layout:
            d = os.path.join(out, folder, "bars", tf)
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, sym + ".bars")
            arrays = bars_arrays(seed)
            barsbin.write_bars_bin(p, arrays, 0.00001, 5)
            os.utime(p, (OLD, OLD))
            self.bars[(name, folder, tf, sym)] = arrays
        # a leftover tmp file in the bulk folder must be ignored
        with open(os.path.join(out, "2_send_bulk", "bars", "M15", "EURUSD.bars.tmp"), "wb") as f:
            f.write(b"partial")
        for fn in ("specs_snapshot.tsv", "calc_checks.tsv", "README.txt"):
            with open(os.path.join(out, "4_SEALED_do_not_send", fn), "w") as f:
                f.write("SECRET " + fn + "\n")
        return out

    def env(self, repo=True, roots=True, extra=None):
        e = dict(os.environ)
        e["HOME"] = self.home
        e.pop("MT5BOT_REPO", None)
        e.pop("MT5BOT_SEARCH_ROOTS", None)
        if roots:
            e["MT5BOT_SEARCH_ROOTS"] = self.support + ":" + self.wine
        if repo:
            e["MT5BOT_REPO"] = self.repo
        if extra:
            e.update(extra)
        return e

    def run(self, script, args=(), **kw):
        return subprocess.run(["bash", script] + list(args), stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                              env=self.env(**kw), cwd=os.path.dirname(self.home), timeout=300)


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


def snapshot(root):
    snap = {}
    for dp, _, fns in os.walk(root):
        for fn in fns:
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, root)
            with open(p, "rb") as f:
                snap[rel] = (hashlib.sha256(f.read()).hexdigest(), os.stat(p).st_mtime_ns)
    return snap


def same_arrays(got, arrays):
    for k in ("time", "open", "high", "low", "close", "tick_volume", "spread", "real_volume"):
        assert np.array_equal(got[k], np.asarray(arrays[k]).astype(got[k].dtype)), k


# ----------------------------------------------------------------------------------------------
def test_scripts_are_executable_and_syntax_ok():
    for s in (INSTALL, COLLECT):
        assert os.access(s, os.X_OK), s
        with open(s) as f:
            lines = f.read().split("\n")
        assert lines[0] == "#!/bin/bash"
        assert 'cd "$(dirname "$0")"' in "\n".join(lines[:12])
        r = subprocess.run(["bash", "-n", s], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        assert "Press any key to close" in "\n".join(lines)


def test_no_bash4_features():
    bad = [r"declare\s+-A", r"\bmapfile\b", r"\breadarray\b", r"\$\{[A-Za-z_0-9]+,,", r"\$\{[A-Za-z_0-9]+\^\^",
           r"\|&", r"&>>", r"\bcoproc\b", r"local\s+-n\b", r"\breadlink\s+-f", r"\brealpath\b",
           r"\bgrep\s+-P", r"sed\s+-r", r"find\b.*-printf", r"date\s+-d", r"\$\{[A-Za-z_0-9]+@[UuLQ]\}"]
    for s in (INSTALL, COLLECT):
        txt = open(s).read()
        for pat in bad:
            assert not re.search(pat, txt), (s, pat)


@pytest.mark.skipif(shutil.which("shellcheck") is None, reason="shellcheck not installed")
def test_shellcheck_clean():
    for s in (INSTALL, COLLECT):
        r = subprocess.run(["shellcheck", "-s", "bash", s], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout


# ----------------------------------------------------------------------------------------------
def test_install_copies_into_every_scripts_folder(world):
    r = world.run(INSTALL)
    assert r.returncode == 0, r.stdout
    src = open(MQ5, "rb").read()
    for s in world.scripts:
        with open(os.path.join(s, "Mt5BotExport.mq5"), "rb") as f:
            assert f.read() == src
        assert s in r.stdout
    assert "DONE" in r.stdout and "What to do next" in r.stdout and "F7" in r.stdout


def test_install_without_scripts_folder_explains_manual_copy(world, tmp_path):
    empty = tmp_path / "empty root"
    empty.mkdir()
    r = world.run(INSTALL, extra={"MT5BOT_SEARCH_ROOTS": str(empty)})
    assert r.returncode == 1
    assert "Open Data Folder" in r.stdout and "PROBLEM" in r.stdout


# ----------------------------------------------------------------------------------------------
def test_collect_stages_small_and_gz_and_nothing_sealed(world):
    r = world.run(COLLECT)
    assert r.returncode == 0, r.stdout
    assert "DONE" in r.stdout and "Commit to main" in r.stdout and "Push origin" in r.stdout
    assert re.search(r"Totals: \d+ files, [\d.]+ MB staged", r.stdout)
    for name in ("mt5bot_export", "mt5bot_export_quicktest"):
        base = os.path.join(world.repo, name)
        assert os.path.isfile(os.path.join(base, "small", "inventory_bars.tsv"))
        assert os.path.isfile(os.path.join(base, "small", "summary.txt"))
        assert not os.path.exists(os.path.join(base, "small", "half_written.tsv.tmp"))
        for tf, sym in (("M15", "EURUSD"), ("H1", "AAPL.US"), ("D1", "AAPL.US")):
            gz = os.path.join(base, "bulk", "bars", tf, sym + ".bars.gz")
            assert os.path.isfile(gz), gz
            got = barsbin.load_bars_bin(gz)
            folder = "2_send_bulk"
            same_arrays(got, world.bars[(name, folder, tf, sym)])
            orig = barsbin.load_bars_bin(os.path.join(world.files, name, folder, "bars", tf, sym + ".bars"))
            same_arrays(got, orig)
        assert not os.path.exists(os.path.join(base, "bulk", "bars", "M15", "EURUSD.bars.tmp.gz"))
        assert not os.path.exists(os.path.join(base, "local"))
    # nothing of 3_ or 4_ anywhere in the repository (names, folder names, content)
    for dp, dn, fns in os.walk(world.repo):
        if ".git" in dp.split(os.sep):
            continue
        for x in dn + fns:
            assert "3_keep_local" not in x and "4_SEALED" not in x and "specs_snapshot" not in x, x
        for fn in fns:
            if fn.startswith("manifest"):
                continue
            with open(os.path.join(dp, fn), "rb") as f:
                assert b"SECRET" not in f.read()
    # the 3_/4_ bar files are only present in the manifest as hashes
    assert not any(f.endswith(".bars") for _, _, fns in os.walk(world.repo) for f in fns)


def test_collect_manifest_lists_all_four_folders_with_correct_hashes(world):
    r = world.run(COLLECT)
    assert r.returncode == 0, r.stdout
    name = "mt5bot_export"
    out = os.path.join(world.files, name)
    with open(os.path.join(world.repo, name, "manifest_sha256.tsv")) as f:
        lines = f.read().split("\n")
    assert lines[0] == "path\tbytes\tsha256"
    rows = [ln.split("\t") for ln in lines[1:] if ln]
    listed = {p: (int(b), s) for p, b, s in rows}
    expect = {}
    for folder in ("1_send_now_small", "2_send_bulk", "3_keep_local", "4_SEALED_do_not_send"):
        for dp, _, fns in os.walk(os.path.join(out, folder)):
            for fn in fns:
                if fn.endswith(".tmp"):
                    continue
                p = os.path.join(dp, fn)
                rel = os.path.relpath(p, out).replace(os.sep, "/")
                data = open(p, "rb").read()
                expect[rel] = (len(data), hashlib.sha256(data).hexdigest())
    assert listed == expect
    for folder in ("1_send_now_small", "2_send_bulk", "3_keep_local", "4_SEALED_do_not_send"):
        assert any(p.startswith(folder + "/") for p in listed), folder
    assert "4_SEALED_do_not_send/bars/H1/EURUSD.bars" in listed
    assert "3_keep_local/bars/M1/EURUSD.bars" in listed
    # lines are sorted and the file has no state/ entries
    assert [r[0] for r in rows] == sorted(r[0] for r in rows)
    assert not any(p.startswith("state/") for p in listed)


def test_collect_also_local_adds_only_that_timeframe(world):
    r = world.run(COLLECT, ["--also-local", "M5"])
    assert r.returncode == 0, r.stdout
    base = os.path.join(world.repo, "mt5bot_export")
    gz = os.path.join(base, "local", "bars", "M5", "EURUSD.bars.gz")
    assert os.path.isfile(gz)
    same_arrays(barsbin.load_bars_bin(gz), world.bars[("mt5bot_export", "3_keep_local", "M5", "EURUSD")])
    assert not os.path.exists(os.path.join(base, "local", "bars", "M1"))
    # the sealed folder is still never copied
    for dp, dn, fns in os.walk(world.repo):
        assert not any("SEALED" in x for x in dn + fns)


def test_collect_rejects_bad_argument(world):
    r = world.run(COLLECT, ["--also-local", "H4"])
    assert r.returncode == 1 and "PROBLEM" in r.stdout
    r = world.run(COLLECT, ["--whatever"])
    assert r.returncode == 1 and "PROBLEM" in r.stdout
    assert not os.path.exists(os.path.join(world.repo, "mt5bot_export"))


def test_collect_is_idempotent(world):
    r1 = world.run(COLLECT, ["--also-local", "M1"])
    assert r1.returncode == 0, r1.stdout
    s1 = snapshot(world.repo)
    r2 = world.run(COLLECT, ["--also-local", "M1"])
    assert r2.returncode == 0, r2.stdout
    s2 = snapshot(world.repo)
    assert set(s1) == set(s2)
    for rel in s1:
        assert s1[rel][0] == s2[rel][0], rel                 # same content
        if rel.endswith(".gz"):
            assert s1[rel][1] == s2[rel][1], rel             # compressed files were not rewritten
    assert "already up to date" in r2.stdout
    # a changed source file is picked up again
    p = os.path.join(world.files, "mt5bot_export", "2_send_bulk", "bars", "D1", "AAPL.US.bars")
    new = bars_arrays(99)
    barsbin.write_bars_bin(p, new, 0.00001, 5)
    r3 = world.run(COLLECT)
    assert r3.returncode == 0
    gz = os.path.join(world.repo, "mt5bot_export", "bulk", "bars", "D1", "AAPL.US.bars.gz")
    same_arrays(barsbin.load_bars_bin(gz), new)


def test_collect_refuses_files_over_95mb(world):
    big = os.path.join(world.files, "mt5bot_export", "1_send_now_small", "huge.tsv")
    with open(big, "wb") as f:
        f.truncate(96 * 1000 * 1000)                          # sparse, costs no disk
    r = world.run(COLLECT)
    assert r.returncode == 1, r.stdout
    assert "REFUSED" in r.stdout and "huge.tsv" in r.stdout and "PROBLEM" in r.stdout
    assert not os.path.exists(os.path.join(world.repo, "mt5bot_export", "small", "huge.tsv"))
    assert os.path.isfile(os.path.join(world.repo, "mt5bot_export", "small", "summary.txt"))
    for dp, _, fns in os.walk(world.repo):
        for fn in fns:
            assert os.path.getsize(os.path.join(dp, fn)) <= 95 * 1000 * 1000


def test_collect_finds_default_repo_location(world):
    default = os.path.join(world.home, "Documents", "GitHub", "robertino-mt5-data")
    os.makedirs(os.path.join(default, ".git"))
    r = world.run(COLLECT, repo=False)
    assert r.returncode == 0, r.stdout
    assert os.path.isfile(os.path.join(default, "mt5bot_export", "small", "summary.txt"))


def test_collect_finds_repo_by_search_within_home(world):
    moved = os.path.join(world.home, "Desktop", "stuff", "robertino-mt5-data")
    os.makedirs(os.path.join(moved, ".git"))
    r = world.run(COLLECT, repo=False)
    assert r.returncode == 0, r.stdout
    assert os.path.isfile(os.path.join(moved, "mt5bot_export", "small", "summary.txt"))


def test_collect_without_repo_explains_cloning(world):
    r = world.run(COLLECT, repo=False)
    assert r.returncode == 1
    assert "GitHub Desktop" in r.stdout and "Clone" in r.stdout and "PROBLEM" in r.stdout


def test_collect_without_export_folder(world, tmp_path):
    empty = tmp_path / "nothing here"
    empty.mkdir()
    r = world.run(COLLECT, extra={"MT5BOT_SEARCH_ROOTS": str(empty)})
    assert r.returncode == 1 and "PROBLEM" in r.stdout and "MetaTrader" in r.stdout
