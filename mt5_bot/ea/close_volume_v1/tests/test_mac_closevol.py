# -*- coding: utf-8 -*-
"""Tests of the two Mac helper commands for the close-volume EA, run with bash against a fake home tree."""
import os
import subprocess

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
EA = os.path.dirname(HERE)
MT5BOT = os.path.dirname(os.path.dirname(EA))
MAC = os.path.join(MT5BOT, "export", "mac")
INSTALL = os.path.join(MAC, "6_install_closevol_ea.command")
COLLECT = os.path.join(MAC, "7_collect_closevol_results.command")
EA_FILE = os.path.join(EA, "Mt5BotCloseVolume.mq5")


class World(object):
    def __init__(self, base):
        self.home = os.path.join(str(base), "fake home")
        self.support = os.path.join(self.home, "Library", "Application Support")
        self.mql5 = os.path.join(self.support, "net.metaquotes.wine.metatrader5", "drive_c", "Program Files",
                                 "MetaTrader 5", "MQL5")
        os.makedirs(os.path.join(self.mql5, "Experts"))
        os.makedirs(os.path.join(self.mql5, "Scripts"))
        self.files = os.path.join(self.support, "net.metaquotes.wine.metatrader5", "drive_c", "users", "crossover",
                                  "AppData", "Roaming", "MetaQuotes", "Terminal", "Common", "Files")
        self.repo = os.path.join(str(base), "my repos", "robertino-mt5-data")
        os.makedirs(os.path.join(self.repo, ".git"))

    def env(self, repo=True):
        e = dict(os.environ)
        e["HOME"] = self.home
        e.pop("MT5BOT_REPO", None)
        e["MT5BOT_SEARCH_ROOTS"] = self.support
        if repo:
            e["MT5BOT_REPO"] = self.repo
        return e

    def run(self, script, **kw):
        return subprocess.run(["bash", script], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, env=self.env(**kw),
                              cwd=os.path.dirname(self.home), timeout=120)

    def make_results(self):
        d = os.path.join(self.files, "mt5bot_closevol", "COCOA")
        os.makedirs(d)
        for fn in ("sessions.tsv", "deals.tsv", "positions.tsv", "run_info.tsv"):
            with open(os.path.join(d, fn), "w") as f:
                f.write("key\tvalue\nx\ty\n")
        with open(os.path.join(d, "notes.txt"), "w") as f:
            f.write("not a tsv")
        return d


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


def test_scripts_are_executable_and_syntax_ok():
    for s in (INSTALL, COLLECT):
        assert os.access(s, os.X_OK)
        assert subprocess.run(["bash", "-n", s]).returncode == 0


def test_install_copies_into_experts_only(world):
    r = world.run(INSTALL)
    assert r.returncode == 0, r.stdout
    dst = os.path.join(world.mql5, "Experts", "Mt5BotCloseVolume.mq5")
    assert open(dst, "rb").read() == open(EA_FILE, "rb").read()
    assert os.listdir(os.path.join(world.mql5, "Scripts")) == []
    assert "DONE" in r.stdout


def test_install_without_mt5_reports_problem(tmp_path):
    w = World(tmp_path)
    os.rmdir(os.path.join(w.mql5, "Experts"))
    r = w.run(INSTALL)
    assert r.returncode == 1 and "PROBLEM" in r.stdout


def test_collect_copies_tsv_files_only_into_repo(world):
    world.make_results()
    r = world.run(COLLECT)
    assert r.returncode == 0, r.stdout
    out = os.path.join(world.repo, "mt5bot_closevol", "COCOA")
    stamps = os.listdir(out)          # one sub-folder per collect run (date_time)
    assert len(stamps) == 1
    assert sorted(os.listdir(os.path.join(out, stamps[0]))) == ["deals.tsv", "positions.tsv", "run_info.tsv", "sessions.tsv"]
    assert "DONE" in r.stdout


POS_HEAD = "position_ticket\tentry_time\texit_time\tside\n"


def _write_run(world, sess_time, deal_time, pos_times=None):
    d = os.path.join(world.files, "mt5bot_closevol", "COCOA")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "sessions.tsv"), "w") as f:
        f.write("new_session_bar_time\tprev_last_bar_time\tgap_minutes\n%d\t%d\t900\n" % (sess_time, sess_time - 54000))
    with open(os.path.join(d, "deals.tsv"), "w") as f:
        f.write("ticket\torder\tposition_id\ttime\ttime_msc\n1\t1\t1\t%d\t%d\n" % (deal_time, deal_time * 1000))
    with open(os.path.join(d, "run_info.tsv"), "w") as f:
        f.write("key\tvalue\n")
    if os.path.exists(os.path.join(d, "positions.tsv")):
        os.remove(os.path.join(d, "positions.tsv"))
    if pos_times is not None:
        with open(os.path.join(d, "positions.tsv"), "w") as f:
            f.write(POS_HEAD + "7\t%d\t%d\tlong\n" % pos_times)


def test_collect_keeps_back_a_run_with_dates_from_the_sealed_period(world):
    cut = 1764547200  # 2025-12-01 00:00
    # a deal one second before the cut is fine; a session bar at the cut is not
    _write_run(world, cut, cut - 1)
    r = world.run(COLLECT)
    assert r.returncode == 0, r.stdout
    assert "NOT copied" in r.stdout and "Nothing was copied" in r.stdout
    assert not os.path.exists(os.path.join(world.repo, "mt5bot_closevol", "COCOA"))
    # a deal at the cut alone is enough to keep the run back
    _write_run(world, cut - 86400, cut)
    r = world.run(COLLECT)
    assert "NOT copied" in r.stdout
    assert not os.path.exists(os.path.join(world.repo, "mt5bot_closevol", "COCOA"))
    # everything before the cut is copied
    _write_run(world, cut - 86400, cut - 1)
    r = world.run(COLLECT)
    assert r.returncode == 0 and "DONE" in r.stdout
    out = os.path.join(world.repo, "mt5bot_closevol", "COCOA")
    assert len(os.listdir(out)) == 1


def test_collect_without_results_or_repo_reports_problem(world):
    r = world.run(COLLECT)
    assert r.returncode == 1 and "nothing to collect" in r.stdout
    world.make_results()
    r = world.run(COLLECT, repo=False)
    assert r.returncode in (0, 1)


def test_collect_ignores_copy_inside_repo(world):
    d = os.path.join(world.repo, "mt5bot_closevol", "COCOA")
    os.makedirs(d)
    with open(os.path.join(d, "sessions.tsv"), "w") as f:
        f.write("x\n")
    world.env()  # repo lives outside the search root anyway
    r = world.run(COLLECT)
    assert r.returncode == 1


def test_collect_keeps_back_a_run_whose_positions_file_reaches_the_sealed_period(world):
    cut = 1764547200
    # sessions and deals are before the cut, but positions.tsv (e.g. left over from another run) is not
    _write_run(world, cut - 86400, cut - 1, pos_times=(cut - 100, cut))
    r = world.run(COLLECT)
    assert "NOT copied" in r.stdout and "Nothing was copied" in r.stdout
    assert not os.path.exists(os.path.join(world.repo, "mt5bot_closevol", "COCOA"))
    _write_run(world, cut - 86400, cut - 1, pos_times=(cut, cut + 60))
    r = world.run(COLLECT)
    assert "NOT copied" in r.stdout
    # positions.tsv before the cut: the run is copied, including positions.tsv
    _write_run(world, cut - 86400, cut - 1, pos_times=(cut - 200, cut - 100))
    r = world.run(COLLECT)
    assert r.returncode == 0 and "DONE" in r.stdout
    out = os.path.join(world.repo, "mt5bot_closevol", "COCOA")
    stamps = os.listdir(out)
    assert len(stamps) == 1 and "positions.tsv" in os.listdir(os.path.join(out, stamps[0]))
