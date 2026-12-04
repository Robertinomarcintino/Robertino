import os
import subprocess
from pathlib import Path

SCRIPT = str(Path(__file__).resolve().parents[3] / "export" / "mac" / "8_install_hybrid_bot.command")


def run(tmp_path, with_files=True, with_mt5=True, with_old=True, with_new=True):
    dl = tmp_path / "Downloads"
    dl.mkdir()
    sup = tmp_path / "Support"
    sup.mkdir()
    if with_files:
        if with_old:
            (dl / "Robertino_Hybrid_v1.mq5").write_bytes(b"// owner code \xe2\x80\x94 unchanged\r\n")
        if with_new:
            (dl / "Robertino_Hybrid_v1_1.mq5").write_bytes(b"// owner code v1.1 \xe2\x80\x94 unchanged\r\n")
        (dl / "regime_state.csv").write_bytes(b"date_utc,valid_until_utc,vix_ratio,dfii10_chg20d,cot\r\n")
    exp = sup / "wine" / "drive_c" / "Program Files" / "MetaTrader 5" / "MQL5" / "Experts"
    com = sup / "wine" / "drive_c" / "users" / "u" / "AppData" / "Roaming" / "MetaQuotes" / "Terminal" / "Common" / "Files"
    if with_mt5:
        exp.mkdir(parents=True)
        com.mkdir(parents=True)
    env = dict(os.environ, MT5BOT_DOWNLOADS=str(dl), MT5BOT_SEARCH_ROOTS=str(sup), HOME=str(tmp_path))
    r = subprocess.run(["bash", SCRIPT], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, env=env, timeout=60)
    return r, dl, exp, com


def test_syntax_and_executable():
    assert os.access(SCRIPT, os.X_OK)
    assert subprocess.run(["bash", "-n", SCRIPT]).returncode == 0


def test_copies_files_unchanged_including_old_version(tmp_path):
    r, dl, exp, com = run(tmp_path)
    assert r.returncode == 0 and "ALL DONE" in r.stdout, r.stdout
    for n in ("Robertino_Hybrid_v1_1.mq5", "Robertino_Hybrid_v1.mq5"):
        assert (exp / n).read_bytes() == (dl / n).read_bytes()
    assert (com / "regime_state.csv").read_bytes() == (dl / "regime_state.csv").read_bytes()
    assert sorted(p.name for p in exp.iterdir()) == ["Robertino_Hybrid_v1.mq5", "Robertino_Hybrid_v1_1.mq5"]
    assert sorted(p.name for p in com.iterdir()) == ["regime_state.csv"]
    assert sorted(p.name for p in dl.iterdir()) == ["Robertino_Hybrid_v1.mq5", "Robertino_Hybrid_v1_1.mq5",
                                                    "regime_state.csv"]


def test_old_version_is_optional(tmp_path):
    r, dl, exp, com = run(tmp_path, with_old=False)
    assert r.returncode == 0 and "ALL DONE" in r.stdout, r.stdout
    assert sorted(p.name for p in exp.iterdir()) == ["Robertino_Hybrid_v1_1.mq5"]


def test_new_version_is_required(tmp_path):
    r, dl, exp, com = run(tmp_path, with_new=False)
    assert r.returncode == 1 and "PROBLEM" in r.stdout and "ALL DONE" not in r.stdout
    assert "Robertino_Hybrid_v1_1.mq5" in r.stdout
    assert list(exp.iterdir()) == [] and list(com.iterdir()) == []


def test_next_steps_name_the_new_file(tmp_path):
    r, dl, exp, com = run(tmp_path)
    assert "double-click Robertino_Hybrid_v1_1.mq5" in r.stdout


def test_missing_file_copies_nothing(tmp_path):
    r, dl, exp, com = run(tmp_path, with_files=False)
    assert r.returncode == 1 and "PROBLEM" in r.stdout and "ALL DONE" not in r.stdout
    assert list(exp.iterdir()) == [] and list(com.iterdir()) == []


def test_no_metatrader_reports_problem(tmp_path):
    r, dl, exp, com = run(tmp_path, with_mt5=False)
    assert r.returncode == 1 and "PROBLEM" in r.stdout and "ALL DONE" not in r.stdout


def test_files_next_to_the_command_are_used_first(tmp_path):
    import shutil
    here = tmp_path / "mac"
    here.mkdir()
    script = here / "8_install_hybrid_bot.command"
    shutil.copy(SCRIPT, script)
    (here / "Robertino_Hybrid_v1_1.mq5").write_bytes(b"// v1.1 beside the command\r\n")
    (here / "regime_state.csv").write_bytes(b"date_utc,valid_until_utc,vix_ratio,dfii10_chg20d,cot\r\n")
    sup = tmp_path / "Support"
    exp = sup / "wine" / "drive_c" / "Program Files" / "MetaTrader 5" / "MQL5" / "Experts"
    com = sup / "wine" / "drive_c" / "users" / "u" / "AppData" / "Roaming" / "MetaQuotes" / "Terminal" / "Common" / "Files"
    exp.mkdir(parents=True)
    com.mkdir(parents=True)
    empty = tmp_path / "Downloads"
    empty.mkdir()
    env = dict(os.environ, MT5BOT_DOWNLOADS=str(empty), MT5BOT_SEARCH_ROOTS=str(sup), HOME=str(tmp_path))
    r = subprocess.run(["bash", str(script)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, env=env, timeout=60)
    assert r.returncode == 0 and "ALL DONE" in r.stdout, r.stdout
    assert (exp / "Robertino_Hybrid_v1_1.mq5").read_bytes() == b"// v1.1 beside the command\r\n"
    assert (com / "regime_state.csv").exists()


def test_private_files_beside_the_command_are_ignored_by_git():
    gi = (Path(SCRIPT).parent / ".gitignore").read_text()
    assert "Robertino_Hybrid_v1*.mq5" in gi and "regime_state.csv" in gi
