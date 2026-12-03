import sys
from pathlib import Path

MT5 = Path(__file__).resolve().parents[2]
for p in (MT5, MT5 / "tester", MT5 / "export"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
