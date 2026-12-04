# -*- coding: utf-8 -*-
"""Writes research/p3_macross/cell_list.txt (the cells of section 3ar) BEFORE any run; the run scripts assert that the file equals what the code builds and record its SHA-256."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_macross import common_ma as CM  # noqa: E402

if __name__ == "__main__":
    CM.assert_frozen()
    cells = CM.build_cells()
    CM.CELL_LIST.write_text(CM.cell_list_text(cells))
    print("cells", len(cells), "sha256", CM.sha(CM.CELL_LIST))
