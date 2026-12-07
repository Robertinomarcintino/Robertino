# -*- coding: utf-8 -*-
"""Cuts a chart-platform export file at the start of the sealed period BEFORE anything else reads it (lead, 2026-12-07, issue I-054).

    python -m research.p3_videoset_d.seal_cut <file.csv> [<file2.csv> ...]

For each file: writes `<name>.cut.csv` next to it with the header and every row whose bar time is before SEALED_START (PLAN section 4: the sealed
period starts 2025-12-01), then DELETES the original. Prints counts and the first / last kept time only; never a value of a removed row.
Rows are copied as text, unchanged. A file whose time column cannot be read is left untouched and reported.

Where the cut lies (corrected 2026-12-07, I-054): the chart platform stamps a bar with its OPENING time in UTC, and the trading day of Monday 2025-12-01 opens on
Sunday 2025-11-30 at 17:00 New York time (22:00 UTC). Our own data (broker server time) counts that bar as 2025-12-01, so it is sealed. The cut is therefore
Saturday 2025-11-29 00:00 UTC: everything stamped on or after it is removed. For markets that trade at weekends this removes two more days than strictly
needed, which only makes an equality test slightly shorter.
"""
from __future__ import annotations

import csv
import io
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import export_csv as X

SEALED_START = int(datetime(2025, 11, 29, tzinfo=timezone.utc).timestamp())      # see the module text: first sealed bar opens 2025-11-30 22:00 UTC
SEALED_START_MS = SEALED_START * 1000


def cut_text(text: str) -> tuple:
    """-> (kept_text, n_kept, n_removed, first_kept_t, last_kept_t). Header line kept as it is."""
    lines = text.splitlines()
    if not lines:
        raise X.ExportFormatError("empty file")
    delim = X._delimiter(lines[0])
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    head = [h.strip().lower() for h in rows[0]]
    names = list(X.TIME_NAMES) + list(X.TIME_ALIASES)
    idx = next((head.index(n) for n in names if n in head), None)
    if idx is None:
        raise X.ExportFormatError("no time column in the header")
    body = [r for r in rows[1:] if any(c.strip() for c in r)]
    t = X.parse_time([r[idx] for r in body])[0]
    keep = [i for i in range(len(body)) if int(t[i]) < SEALED_START]
    out = io.StringIO()
    w = csv.writer(out, delimiter=delim, lineterminator="\n")
    w.writerow(rows[0])
    for i in keep:
        w.writerow(body[i])
    first = int(t[keep[0]]) if keep else None
    last = int(t[keep[-1]]) if keep else None
    return out.getvalue(), len(keep), len(body) - len(keep), first, last


def cut_file(path) -> Path:
    p = Path(path)
    text = X._read_text(p)
    kept, n_keep, n_drop, first, last = cut_text(text)
    dst = p.with_name(p.stem + ".cut.csv")
    dst.write_text(kept, encoding="utf-8")
    p.unlink()
    f = lambda s: "-" if s is None else datetime.fromtimestamp(s, timezone.utc).strftime("%Y-%m-%d %H:%M")
    print("%s: kept %d rows (%s to %s UTC), removed %d rows of the sealed period, original deleted -> %s" % (p.name, n_keep, f(first), f(last), n_drop, dst.name))
    return dst


def assert_unsealed(t) -> None:
    """Raises if any bar time lies in the sealed period: such a file must go through seal_cut first."""
    import numpy as np
    t = np.asarray(t)
    if len(t) and int(t.max()) >= SEALED_START:
        raise SystemExit("REFUSED: the data contains %d rows of the sealed period (trading day 2025-12-01 and later). Run `python -m research.p3_videoset_d.seal_cut <file>` first."
                         % int((t >= SEALED_START).sum()))


def main(argv=None) -> int:
    a = sys.argv[1:] if argv is None else argv
    if not a:
        print(__doc__)
        return 2
    rc = 0
    for f in a:
        try:
            cut_file(f)
        except X.ExportFormatError as e:
            print("%s: NOT CUT, left untouched: %s" % (Path(f).name, e))
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
