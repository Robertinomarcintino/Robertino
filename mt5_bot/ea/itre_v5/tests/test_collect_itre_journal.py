import os
import subprocess
from pathlib import Path

SCRIPT = str(Path(__file__).resolve().parents[3] / "export" / "mac" / "11_collect_itre_journal.command")
NINE = str(Path(__file__).resolve().parents[3] / "export" / "mac" / "9_collect_hybrid_journal.command")


def line(src, msg, code="CS"):
    return "%s\t0\t21:43:40.428\t%s\t%s\r\n" % (code, src, msg)


def make_log(tmp_path, last_date="2022.03.15", with_run=True, with_hybrid_only=False):
    sup = tmp_path / "Support"
    logs = sup / "wine" / "drive_c" / "Program Files" / "MetaTrader 5" / "Tester" / "Agent-127.0.0.1-3000" / "logs"
    logs.mkdir(parents=True)
    t = line("Tester", "Cocoa,M1: testing of Experts\\Mt5BotCloseVolume.ex5 from 2017.09.01 00:00 to 2025.11.30 00:00 started with inputs:")
    t += line("Core 01", "2018.01.02 20:28:00   deal performed [#2 buy 1 Cocoa at 1900.0]")
    if with_hybrid_only:
        t += line("Tester", "US30,H1: testing of Experts\\Robertino_Hybrid_v1_1.ex5 from 2019.01.01 00:00 to 2021.12.31 00:00 started with inputs:")
    if with_run:
        t += line("Tester", "XAUUSD,M5: testing of Experts\\ITRE_v5.ex5 from 2022.01.01 00:00 to 2022.06.30 00:00 started with inputs:")
        t += line("Tester", "  InpPreset=0")
        t += line("Tester", "  === 2. STEP 0 - SAFETY SUPERVISOR ===")
        t += line("Tester", "\"bases\\PepperstoneUK-Demo\\history\\XAUUSD\\2022.hcc\" loaded")
        t += line("Core 01", "2022.01.03 09:05:03   [ARMED] LONG pool 1800.00 (A(box)) extreme 1799.50")
        t += line("Core 01", "%s 12:00:00   [SKIP] ENTRY bar x: clamp abort" % last_date)
        t += line("Core 01", "[GATES] S0_ALL_SIX evaluated=10 passed=3 blocked=7")
        t += line("Core 01", "final balance 10432.10 USD")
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


def test_copies_header_inputs_sim_lines_gates_and_final_balance_without_identity(tmp_path):
    r, repo = make_log(tmp_path)
    assert r.returncode == 0 and "ALL DONE" in r.stdout, r.stdout
    files = list((repo / "mt5bot_itre").glob("*/tester_journal.txt"))
    assert len(files) == 1
    text = files[0].read_text()
    L = text.splitlines()
    assert "ITRE_v5" in L[0] and "from 2022.01.01" in L[0]
    assert any(x.strip() == "InpPreset=0" for x in L)
    assert any("[ARMED] LONG" in x for x in L) and any("[SKIP] ENTRY" in x for x in L)
    assert any(x.startswith("[GATES] S0_ALL_SIX") for x in L)       # kept although it has no simulated-time prefix
    assert L[-1].startswith("final balance")
    for bad in ("Pepperstone", "Program Files", "Cocoa", "STEP 0", "Agent-", "log file"):
        assert bad not in text and bad not in r.stdout, bad


def test_run_reaching_the_sealed_period_is_kept_back_unchanged_rule(tmp_path):
    r, repo = make_log(tmp_path, last_date="2025.12.01")
    assert r.returncode == 1 and "PROBLEM" in r.stdout and "ALL DONE" not in r.stdout
    assert not (repo / "mt5bot_itre").exists()


def test_no_itre_run_reports_problem(tmp_path):
    r, repo = make_log(tmp_path, with_run=False, with_hybrid_only=True)
    assert r.returncode == 1 and "PROBLEM" in r.stdout
    assert not (repo / "mt5bot_itre").exists()


def test_sealed_rule_text_is_the_same_as_command_9():
    a = Path(NINE).read_text()
    b = Path(SCRIPT).read_text()
    rule = 'if (substr(msg, 1, 10) >= "2025.12.01") print "x" > flag'
    assert rule in a and rule in b
    assert "sealed.flag" in b and "run kept back (sealed period)" in b
