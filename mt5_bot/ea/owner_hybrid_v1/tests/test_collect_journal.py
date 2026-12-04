import os
import subprocess
from pathlib import Path

SCRIPT = str(Path(__file__).resolve().parents[3] / "export" / "mac" / "9_collect_hybrid_journal.command")


def line(src, msg, code="CS"):
    return "%s\t0\t21:43:40.428\t%s\t%s\r\n" % (code, src, msg)


def make_log(tmp_path, last_date="2021.12.15", with_run=True):
    sup = tmp_path / "Support"
    logs = sup / "wine" / "drive_c" / "Program Files" / "MetaTrader 5" / "Tester" / "Agent-127.0.0.1-3000" / "logs"
    logs.mkdir(parents=True)
    t = line("Tester", "Cocoa,M1: testing of Experts\\Mt5BotCloseVolume.ex5 from 2017.09.01 00:00 to 2025.11.30 00:00 started with inputs:")
    t += line("Core 01", "2018.01.02 20:28:00   deal performed [#2 buy 1 Cocoa at 1900.0]")
    t += line("Tester", "\"bases\\PepperstoneUK-Demo\\ticks\\Cocoa\\202001.tkc\" download")
    if with_run:
        t += line("Tester", "US30,H1: testing of Experts\\Robertino_Hybrid_v1_1.ex5 from 2019.01.01 00:00 to 2021.12.31 00:00 started with inputs:")
        t += line("Tester", "  InpEnableRiskGovernor=true")
        t += line("Tester", "  === 1. MASTER MODE SWITCHES ===")
        t += line("Tester", "\"bases\\PepperstoneUK-Demo\\history\\US30\\2019.hcc\" loaded")
        t += line("Core 01", "2019.01.03 17:00:00   [WATCH] US30 long breakout watch from bar 2019.01.03 16:00, trigger 23000.00")
        t += line("Core 01", "%s 20:00:00   [SKIP] XAU bar: signal not traded: outside busy window" % last_date)
        t += line("Core 01", "final balance 93072.86 USD")
        t += line("Core 01", "log file \"C:\\Program Files\\MetaTrader 5\\Tester\\Agent-127.0.0.1-3000\\logs\\20261204.log\" written")
    (logs / "20261204.log").write_bytes(b"\xff\xfe" + t.encode("utf-16-le"))
    repo = tmp_path / "robertino-mt5-data"
    (repo / ".git").mkdir(parents=True)
    env = dict(os.environ, MT5BOT_SEARCH_ROOTS=str(sup), MT5BOT_REPO=str(repo), HOME=str(tmp_path))
    r = subprocess.run(["bash", SCRIPT], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, env=env, timeout=60)
    return r, repo


def test_syntax_and_executable():
    assert os.access(SCRIPT, os.X_OK)
    assert subprocess.run(["bash", "-n", SCRIPT]).returncode == 0


def test_copies_only_the_last_hybrid_run_without_identity(tmp_path):
    r, repo = make_log(tmp_path)
    assert r.returncode == 0 and "ALL DONE" in r.stdout, r.stdout
    files = list((repo / "mt5bot_hybrid").glob("*/tester_journal.txt"))
    assert len(files) == 1
    text = files[0].read_text()
    L = text.splitlines()
    assert "Robertino_Hybrid_v1_1" in L[0] and "from 2019.01.01" in L[0]
    assert any(x.strip() == "InpEnableRiskGovernor=true" for x in L)
    assert any("[WATCH] US30" in x for x in L) and any("[SKIP] XAU" in x for x in L)
    assert L[-1].startswith("final balance")
    assert "Pepperstone" not in text and "Program Files" not in text and "Cocoa" not in text and "MASTER MODE" not in text
    assert "Pepperstone" not in r.stdout


def test_run_reaching_the_sealed_period_is_kept_back(tmp_path):
    r, repo = make_log(tmp_path, last_date="2025.12.01")
    assert r.returncode == 1 and "PROBLEM" in r.stdout and "ALL DONE" not in r.stdout
    assert not (repo / "mt5bot_hybrid").exists()


def test_no_hybrid_run_reports_problem(tmp_path):
    r, repo = make_log(tmp_path, with_run=False)
    assert r.returncode == 1 and "PROBLEM" in r.stdout
    assert not (repo / "mt5bot_hybrid").exists()
