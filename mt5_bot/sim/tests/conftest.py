import sys
from pathlib import Path

MT5 = Path(__file__).resolve().parents[2]
for p in (MT5, MT5 / "tester"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


def pytest_configure(config):
    config.addinivalue_line("markers", "realdata: uses the quick-test export if present; code checks only")
