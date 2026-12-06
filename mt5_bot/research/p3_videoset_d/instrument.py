# -*- coding: utf-8 -*-
"""Builds the "output-only copy" of a third-party Pine source for the platform run: the source text byte for byte, then appended plot lines. Writes ONLY into the private folder.

    python -m research.p3_videoset_d.instrument <short> <plots.txt>

 <short>      the rebuild `ind_<short>.py` (module in this package or a path); its META gives source_file, source_sha256 and the output keys.
 <plots.txt>  kept in the private folder next to the output (it names the source's own variables, so it is third-party-derived and never goes into the repository). One line per META output key:
                  key = <Pine expression>          # global (not local-scope) variable or expression of the source; comment lines start with # or //
              events: a bool expression (wrapped as `(expr) ? 1 : 0`); side: a number +1/-1/0; line / value / zone: a float.
 Output: <private>/instrumented/<short>.instrumented.pine ; the plots are, in order: bar_index, time, o, h, l, c, v, then every META output (plot title = key).
Refused: a source whose SHA-256 differs from META, an output folder inside the repository or outside the private folder (override only for tests), a missing or surplus key, more than 64 plot calls
in total (existing plot / plotshape / plotchar / plotarrow / plotcandle / plotbar calls counted from the source text, a warning list is printed because a count by text is approximate).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from . import harness as H

PLOT_CALL = re.compile(r"(?<![\w.])plot(?:shape|char|arrow|candle|bar)?\s*\(")
REPO_ROOT = Path(__file__).resolve().parents[2]


def parse_plots(text: str) -> dict:
    out = {}
    for ln, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("//"):
            continue
        if "=" not in s:
            raise ValueError("plots line %d: expected `key = expression`" % ln)
        k, e = s.split("=", 1)
        k, e = k.strip(), e.strip()
        if k in out:
            raise ValueError("plots line %d: key %r twice" % (ln, k))
        out[k] = e
    return out


def existing_plot_calls(src: str) -> int:
    n = 0
    for line in src.splitlines():
        code = line.split("//", 1)[0]
        n += len(PLOT_CALL.findall(code))
    return n


def build(meta: dict, plots: dict) -> tuple:
    """Returns (text, warnings). The source part is read as bytes and decoded without any change."""
    H.verify_source(meta)
    src = Path(meta["source_file"]).read_bytes().decode("utf-8")
    keys = list(meta["outputs"])
    miss = [k for k in keys if k not in plots]
    extra = [k for k in plots if k not in meta["outputs"]]
    if miss or extra:
        raise ValueError("plots file and META outputs differ: missing %s, surplus %s" % (miss, extra))
    warn = []
    tail = ["", "// ---- appended output plots (rebuild check); everything above is the source text unchanged ----",
            'plot(bar_index, title = "bar_index")', 'plot(time, title = "time")']
    for k, e in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close"), ("v", "volume")):
        tail.append('plot(%s, title = "%s")' % (e, k))
    for k in keys:
        e = plots[k]
        if meta["outputs"][k]["kind"] == "event":
            e = "(%s) ? 1 : 0" % e
        tail.append('plot(%s, title = "%s")' % (e, k))
    total = existing_plot_calls(src) + 7 + len(keys)
    if total > 64:
        raise ValueError("about %d plot calls in total (limit 64): the source already has %d" % (total, existing_plot_calls(src)))
    if total > 56:
        warn.append("about %d plot calls in total, close to the limit of 64 (counted from text)" % total)
    text = src + ("" if src.endswith("\n") else "\n") + "\n".join(tail) + "\n"
    if not text.startswith(src):
        raise AssertionError("source prefix changed")
    return text, warn


def write(meta: dict, plots: dict, short: str, out_dir: Path | None = None, _allow_any_dir: bool = False) -> Path:
    out_dir = Path(out_dir) if out_dir is not None else H.INSTRUMENTED_DIR
    if not _allow_any_dir:
        if out_dir.resolve() != H.INSTRUMENTED_DIR.resolve():
            raise ValueError("output goes only to %s" % H.INSTRUMENTED_DIR)
    if REPO_ROOT in out_dir.resolve().parents or out_dir.resolve() == REPO_ROOT:
        raise ValueError("refusing to write third-party text inside the repository")
    text, warn = build(meta, plots)
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / ("%s.instrumented.pine" % short)
    p.write_text(text, encoding="utf-8")
    for w in warn:
        print("WARNING " + w)
    return p


def main(argv=None) -> int:
    from .compare_tv import load_module
    a = sys.argv[1:] if argv is None else argv
    if len(a) != 2:
        print(__doc__)
        return 2
    mod = load_module(a[0] if (a[0].startswith("ind_") or "/" in a[0] or a[0].endswith(".py") or "." in a[0]) else "ind_" + a[0])
    short = (Path(a[0]).stem if a[0].endswith(".py") else a[0].split(".")[-1])
    short = short[4:] if short.startswith("ind_") else short
    plots = parse_plots(Path(a[1]).read_text(encoding="utf-8"))
    print(write(mod.META, plots, short))
    return 0


if __name__ == "__main__":
    sys.exit(main())
