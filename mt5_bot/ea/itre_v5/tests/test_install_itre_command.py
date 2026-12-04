import os
import shutil
import subprocess
from pathlib import Path

SCRIPT = str(Path(__file__).resolve().parents[3] / "export" / "mac" / "10_install_itre_bot.command")


def run(tmp_path, with_files=True, with_mt5=True, with_scripts_dir=True, with_ea=True, with_sc=True):
    dl = tmp_path / "Downloads"
    dl.mkdir()
    sup = tmp_path / "Support"
    sup.mkdir()
    if with_files:
        if with_ea:
            (dl / "ITRE_v5.mq5").write_bytes(b"// ea \xe2\x80\x94 unchanged\r\n")
        if with_sc:
            (dl / "ITRE_v5_CalendarExport.mq5").write_bytes(b"// script \xe2\x80\x94 unchanged\r\n")
    base = sup / "wine" / "drive_c" / "Program Files" / "MetaTrader 5" / "MQL5"
    exp, scr = base / "Experts", base / "Scripts"
    if with_mt5:
        exp.mkdir(parents=True)
        if with_scripts_dir:
            scr.mkdir(parents=True)
    env = dict(os.environ, MT5BOT_DOWNLOADS=str(dl), MT5BOT_SEARCH_ROOTS=str(sup), HOME=str(tmp_path))
    r = subprocess.run(["bash", SCRIPT], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, env=env, timeout=60)
    return r, dl, exp, scr


def test_syntax_and_executable():
    assert os.access(SCRIPT, os.X_OK)
    assert subprocess.run(["bash", "-n", SCRIPT]).returncode == 0


def test_copies_both_files_unchanged_into_the_right_folders(tmp_path):
    r, dl, exp, scr = run(tmp_path)
    assert r.returncode == 0 and "ALL DONE" in r.stdout, r.stdout
    assert (exp / "ITRE_v5.mq5").read_bytes() == (dl / "ITRE_v5.mq5").read_bytes()
    assert (scr / "ITRE_v5_CalendarExport.mq5").read_bytes() == (dl / "ITRE_v5_CalendarExport.mq5").read_bytes()
    assert [p.name for p in exp.iterdir()] == ["ITRE_v5.mq5"]
    assert [p.name for p in scr.iterdir()] == ["ITRE_v5_CalendarExport.mq5"]
    assert sorted(p.name for p in dl.iterdir()) == ["ITRE_v5.mq5", "ITRE_v5_CalendarExport.mq5"]


def test_next_steps_name_both_files(tmp_path):
    r, *_ = run(tmp_path)
    assert "double-click ITRE_v5.mq5" in r.stdout and "double-click ITRE_v5_CalendarExport.mq5" in r.stdout


def test_each_file_is_required(tmp_path):
    for kw in ({"with_ea": False}, {"with_sc": False}):
        d = tmp_path / ("c" + str(len(kw)) + list(kw)[0])
        d.mkdir()
        r, dl, exp, scr = run(d, **kw)
        assert r.returncode == 1 and "PROBLEM" in r.stdout and "ALL DONE" not in r.stdout
        assert list(exp.iterdir()) == [] and list(scr.iterdir()) == []


def test_missing_files_copy_nothing_and_give_privacy_hint_when_unreadable(tmp_path):
    r, dl, exp, scr = run(tmp_path, with_files=False)
    assert r.returncode == 1 and "PROBLEM" in r.stdout and "ALL DONE" not in r.stdout
    assert list(exp.iterdir()) == [] and list(scr.iterdir()) == []
    src = Path(SCRIPT).read_text()
    assert "Privacy & Security" in src and "Downloads Folder" in src


def test_no_metatrader_or_no_scripts_folder_is_a_problem(tmp_path):
    r, *_ = run(tmp_path, with_mt5=False)
    assert r.returncode == 1 and "PROBLEM" in r.stdout and "ALL DONE" not in r.stdout
    d = tmp_path / "second"
    d.mkdir()
    r, dl, exp, scr = run(d, with_scripts_dir=False)
    assert r.returncode == 1 and "PROBLEM" in r.stdout and "ALL DONE" not in r.stdout


def test_files_next_to_the_command_are_used_first(tmp_path):
    here = tmp_path / "mac"
    here.mkdir()
    script = here / "10_install_itre_bot.command"
    shutil.copy(SCRIPT, script)
    (here / "ITRE_v5.mq5").write_bytes(b"// ea beside\r\n")
    (here / "ITRE_v5_CalendarExport.mq5").write_bytes(b"// script beside\r\n")
    sup = tmp_path / "Support"
    base = sup / "wine" / "drive_c" / "Program Files" / "MetaTrader 5" / "MQL5"
    (base / "Experts").mkdir(parents=True)
    (base / "Scripts").mkdir(parents=True)
    empty = tmp_path / "Downloads"
    empty.mkdir()
    env = dict(os.environ, MT5BOT_DOWNLOADS=str(empty), MT5BOT_SEARCH_ROOTS=str(sup), HOME=str(tmp_path))
    r = subprocess.run(["bash", str(script)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, env=env, timeout=60)
    assert r.returncode == 0 and "ALL DONE" in r.stdout, r.stdout
    assert (base / "Experts" / "ITRE_v5.mq5").read_bytes() == b"// ea beside\r\n"
    assert (base / "Scripts" / "ITRE_v5_CalendarExport.mq5").read_bytes() == b"// script beside\r\n"


def test_private_files_beside_the_command_are_ignored_by_git():
    gi = (Path(SCRIPT).parent / ".gitignore").read_text()
    assert "ITRE_v5*.mq5" in gi and "itre_calendar.csv" in gi
    assert "Robertino_Hybrid_v1*.mq5" in gi and "regime_state.csv" in gi


def test_no_portability_traps():
    src = Path(SCRIPT).read_text()
    assert "stat -f" not in src and "readlink -f" not in src
