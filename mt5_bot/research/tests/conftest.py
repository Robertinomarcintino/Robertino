import shutil
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
for p in (str(MT5), str(HERE), str(MT5 / "export")):
    if p not in sys.path:
        sys.path.insert(0, p)

import fixture_export as fx  # noqa: E402


@pytest.fixture(autouse=True)
def _runs_to_tmp(tmp_path, monkeypatch):
    """Tests never write into the real mt5_bot/runs/."""
    monkeypatch.setenv("MT5BOT_RUNS_ROOT", str(tmp_path / "default_runs"))


@pytest.fixture(scope="session")
def fixture_a(tmp_path_factory):
    return fx.build_fixture(tmp_path_factory.mktemp("fxa"))


@pytest.fixture(scope="session")
def fixture_big(tmp_path_factory):
    """Same fixture, but bars from the validation start on have absurd wicks."""
    return fx.build_fixture(tmp_path_factory.mktemp("fxb"), post_scale=500.0)


@pytest.fixture()
def repo(fixture_a, tmp_path):
    """A private copy of the clean fixture repository (tests may tamper with it)."""
    dst = tmp_path / "repo"
    shutil.copytree(fixture_a["repo"], dst)
    return dst


@pytest.fixture()
def runs(tmp_path):
    return tmp_path / "runs"


EXPORT = fx.EXPORT_NAME
