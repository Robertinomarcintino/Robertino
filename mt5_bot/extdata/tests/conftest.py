"""Guard: no test may change the repository's extdata/coverage.tsv (an earlier version of the fetcher overwrote it with
test-fixture content). Every test that fetches must pass coverage_path=None or a path in tmp_path."""
import hashlib
from pathlib import Path

import pytest

COVERAGE = Path(__file__).resolve().parents[1] / "coverage.tsv"


def _h():
    return hashlib.sha256(COVERAGE.read_bytes()).hexdigest() if COVERAGE.is_file() else None


@pytest.fixture(autouse=True)
def _coverage_tsv_untouched():
    before = _h()
    yield
    assert _h() == before, "a test modified extdata/coverage.tsv"
