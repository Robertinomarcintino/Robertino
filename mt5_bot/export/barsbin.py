# -*- coding: utf-8 -*-
"""Reader and reference writer for the .bars format written by Mt5BotExport.mq5 (numpy only).

A .bars file is a sequence of self-describing blocks, one per calendar year written (a year that
straddles the sealed cut gives one block in the pre-sealed file and one in the sealed file).
All numbers are little-endian.

    int32  magic    = 0x3142354D            (bytes 'M','5','B','1')
    int32  encoding   1 = integer points with deltas, 2 = raw doubles
    int32  n          bars in this block (n >= 1)
    int32  digits
    double point
    int64  time[n]    encoding 1: time[0] absolute epoch, time[i] = t[i] - t[i-1]; encoding 2: absolute
    encoding 1:  int32 open_d[n]  : [0] = open_pts[0]; [i] = open_pts[i] - close_pts[i-1]
                 int32 high_d[n]  : high_pts[i]  - open_pts[i]
                 int32 low_d[n]   : low_pts[i]   - open_pts[i]
                 int32 close_d[n] : close_pts[i] - open_pts[i]
    encoding 2:  double open[n], high[n], low[n], close[n]
    int64  tick_volume[n]
    int32  spread[n]
    int64  real_volume[n]

pts = round-half-away-from-zero(price / point).  A block uses encoding 1 only if, for EVERY price,
|pts| < 2,000,000,000, |pts*point - price| <= point*1e-6 + 1e-12, point > 0, and every delta fits
in int32 (this last condition is stricter than the bare spec; it prevents silent overflow).
Otherwise the whole block uses encoding 2.  Deltas never reach across blocks.

Decoded prices are np.round(pts * point, digits), exactly like barfile.load_bars.
"""
import gzip
import struct

import numpy as np

MAGIC = 0x3142354D
HEADER = struct.Struct("<iiiid")          # magic, encoding, n, digits, point
I32_MAX = 2147483647
PTS_LIMIT = 2000000000.0
PRICE_COLS = ("open", "high", "low", "close")


# ----------------------------------------------------------------------------------------------
# encoding decision (mirrors ToPts / WriteBlock in Mt5BotExport.mq5)
# ----------------------------------------------------------------------------------------------
def _round_half_away(q):
    return np.sign(q) * np.floor(np.abs(q) + 0.5)


def _to_pts(price, point):
    """Return (ok, pts int64). ok is False if any value cannot be represented exactly."""
    price = np.asarray(price, dtype=np.float64)
    with np.errstate(all="ignore"):
        q = price / point
        if not bool(np.all(np.isfinite(q))) or bool(np.any(np.abs(q) >= PTS_LIMIT)):
            return False, None
        r = _round_half_away(q)
        if bool(np.any(np.abs(r) >= PTS_LIMIT)):
            return False, None
        pts = r.astype(np.int64)
        if bool(np.any(np.abs(pts.astype(np.float64) * point - price) > point * 1e-6 + 1e-12)):
            return False, None
    return True, pts


def _encode_block(o, h, l, c, t, point):
    """Returns (encoding, payload) where payload is a dict of arrays to write."""
    if not (np.isfinite(point) and point > 0.0):
        return 2, None
    parts = []
    for arr in (o, h, l, c):
        ok, p = _to_pts(arr, point)
        if not ok:
            return 2, None
        parts.append(p)
    po, ph, pl, pc = parts
    d_o = po.copy()
    d_o[1:] = po[1:] - pc[:-1]
    d_h = ph - po
    d_l = pl - po
    d_c = pc - po
    for d in (d_o, d_h, d_l, d_c):
        if bool(np.any(np.abs(d) > I32_MAX)):
            return 2, None
    d_t = t.copy()
    d_t[1:] = t[1:] - t[:-1]
    return 1, {"time": d_t, "o": d_o.astype("<i4"), "h": d_h.astype("<i4"),
               "l": d_l.astype("<i4"), "c": d_c.astype("<i4")}


# ----------------------------------------------------------------------------------------------
# reference writer (used by tests; documents the format)
# ----------------------------------------------------------------------------------------------
def _open_out(path):
    if str(path).endswith(".gz"):
        return gzip.open(path, "wb", compresslevel=6)
    return open(path, "wb")


def _years_of(t):
    return t.astype("datetime64[s]").astype("datetime64[Y]").astype(np.int64) + 1970


def write_bars_bin(path, arrays, point, digits, block_years=True):
    """Write a .bars (or .bars.gz) file. `arrays`: dict with time, open, high, low, close and
    optionally tick_volume, spread, real_volume. Returns the list of encodings, one per block."""
    t = np.asarray(arrays["time"], dtype=np.int64)
    n = len(t)
    cols = {k: np.asarray(arrays[k], dtype=np.float64) for k in PRICE_COLS}
    tv = np.asarray(arrays.get("tick_volume", np.zeros(n)), dtype=np.int64)
    sp = np.asarray(arrays.get("spread", np.zeros(n)), dtype=np.int32)
    rv = np.asarray(arrays.get("real_volume", np.zeros(n)), dtype=np.int64)
    for a in (cols["open"], cols["high"], cols["low"], cols["close"], tv, sp, rv):
        if len(a) != n:
            raise ValueError("all columns must have the same length")
    if n == 0:
        raise ValueError("no bars to write")
    if block_years:
        yrs = _years_of(t)
        cuts = np.flatnonzero(np.diff(yrs)) + 1
        starts = np.concatenate([[0], cuts])
        ends = np.concatenate([cuts, [n]])
    else:
        starts, ends = np.array([0]), np.array([n])
    encodings = []
    with _open_out(path) as f:
        for a, b in zip(starts.tolist(), ends.tolist()):
            o, h, l, c = (cols[k][a:b] for k in PRICE_COLS)
            enc, pay = _encode_block(o, h, l, c, t[a:b], float(point))
            f.write(HEADER.pack(MAGIC, enc, b - a, int(digits), float(point)))
            if enc == 1:
                f.write(pay["time"].astype("<i8").tobytes())
                for k in ("o", "h", "l", "c"):
                    f.write(pay[k].tobytes())
            else:
                f.write(t[a:b].astype("<i8").tobytes())
                for arr in (o, h, l, c):
                    f.write(arr.astype("<f8").tobytes())
            f.write(tv[a:b].astype("<i8").tobytes())
            f.write(sp[a:b].astype("<i4").tobytes())
            f.write(rv[a:b].astype("<i8").tobytes())
            encodings.append(enc)
    return encodings


# ----------------------------------------------------------------------------------------------
# reader
# ----------------------------------------------------------------------------------------------
def _read_all(path):
    if isinstance(path, (list, tuple)):
        # a file cut into parts at block boundaries: the unpacked parts joined in the given order
        return b"".join(_read_all(p) for p in path)
    if str(path).endswith(".gz"):
        with gzip.open(path, "rb") as f:
            return f.read()
    with open(path, "rb") as f:
        return f.read()


def _take(buf, off, dtype, n, what, block):
    size = np.dtype(dtype).itemsize * n
    if off + size > len(buf):
        raise ValueError("block %d: file truncated while reading %s (need %d bytes, %d left)"
                         % (block, what, size, len(buf) - off))
    arr = np.frombuffer(buf, dtype=dtype, count=n, offset=off)
    return arr, off + size


def load_bars_bin(path):
    """Read a .bars / .bars.gz file (all blocks). Returns a dict shaped like barfile.load_bars:
    time int64, open/high/low/close float64, tick_volume int64, spread int32, real_volume int64,
    meta dict (n, blocks, encodings, block_n, point, digits). Raises ValueError, naming the
    block, on any structural or data violation. `path` may also be a list of part files (a file that
    was cut at block boundaries); they are joined in the given order."""
    buf = _read_all(path)
    if len(buf) == 0:
        raise ValueError("empty file")
    off = 0
    bi = 0
    out = {k: [] for k in ("time", "open", "high", "low", "close", "tick_volume", "spread",
                           "real_volume")}
    encodings, block_n = [], []
    point0 = digits0 = None
    last_t = None
    while off < len(buf):
        if off + HEADER.size > len(buf):
            raise ValueError("block %d: truncated header (%d bytes left)" % (bi, len(buf) - off))
        magic, enc, n, digits, point = HEADER.unpack_from(buf, off)
        off += HEADER.size
        if magic != MAGIC:
            raise ValueError("block %d: bad magic 0x%08X (expected 0x%08X)"
                             % (bi, magic & 0xFFFFFFFF, MAGIC))
        if enc not in (1, 2):
            raise ValueError("block %d: unknown encoding %d" % (bi, enc))
        if n < 1 or n > 100000000:
            raise ValueError("block %d: implausible bar count %d" % (bi, n))
        if not (0 <= digits <= 15):
            raise ValueError("block %d: implausible digits %d" % (bi, digits))
        if enc == 1 and not (np.isfinite(point) and point > 0.0):
            raise ValueError("block %d: encoding 1 needs a positive finite point (got %r)"
                             % (bi, point))
        if point0 is None:
            point0, digits0 = point, digits
        elif (point, digits) != (point0, digits0):
            raise ValueError("block %d: point/digits differ from the first block" % bi)
        tcol, off = _take(buf, off, "<i8", n, "time", bi)
        if enc == 1:
            od, off = _take(buf, off, "<i4", n, "open_d", bi)
            hd, off = _take(buf, off, "<i4", n, "high_d", bi)
            ld, off = _take(buf, off, "<i4", n, "low_d", bi)
            cd, off = _take(buf, off, "<i4", n, "close_d", bi)
            t = np.cumsum(tcol.astype(np.int64))
            od, hd, ld, cd = (x.astype(np.int64) for x in (od, hd, ld, cd))
            close_pts = np.cumsum(od + cd)
            prev_close = np.concatenate([[0], close_pts[:-1]])
            open_pts = od + prev_close
            o = np.round(open_pts * point, digits)
            h = np.round((open_pts + hd) * point, digits)
            l = np.round((open_pts + ld) * point, digits)
            c = np.round(close_pts * point, digits)
        else:
            t = tcol.astype(np.int64)
            o, off = _take(buf, off, "<f8", n, "open", bi)
            h, off = _take(buf, off, "<f8", n, "high", bi)
            l, off = _take(buf, off, "<f8", n, "low", bi)
            c, off = _take(buf, off, "<f8", n, "close", bi)
            o, h, l, c = (x.astype(np.float64) for x in (o, h, l, c))
        tv, off = _take(buf, off, "<i8", n, "tick_volume", bi)
        sp, off = _take(buf, off, "<i4", n, "spread", bi)
        rv, off = _take(buf, off, "<i8", n, "real_volume", bi)
        # ---- validation ----
        if last_t is not None and int(t[0]) <= last_t:
            raise ValueError("block %d: time not strictly increasing across blocks (%d <= %d)"
                             % (bi, int(t[0]), last_t))
        if n > 1 and not bool(np.all(np.diff(t) > 0)):
            bad = int(np.flatnonzero(np.diff(t) <= 0)[0]) + 1
            raise ValueError("block %d: time not strictly increasing at bar %d" % (bi, bad))
        with np.errstate(invalid="ignore"):
            good = (h >= np.maximum(o, c)) & (l <= np.minimum(o, c))
        if not bool(np.all(good)):
            bad = int(np.flatnonzero(~good)[0])
            raise ValueError("block %d: inconsistent OHLC at bar %d (open %r high %r low %r close %r)"
                             % (bi, bad, o[bad], h[bad], l[bad], c[bad]))
        last_t = int(t[-1])
        for k, v in (("time", t), ("open", o), ("high", h), ("low", l), ("close", c),
                     ("tick_volume", tv.astype(np.int64)), ("spread", sp.astype(np.int32)),
                     ("real_volume", rv.astype(np.int64))):
            out[k].append(v)
        encodings.append(int(enc))
        block_n.append(int(n))
        bi += 1
    res = {k: np.concatenate(v) for k, v in out.items()}
    res["time"] = res["time"].astype(np.int64)
    res["spread"] = res["spread"].astype(np.int32)
    res["meta"] = {"n": int(len(res["time"])), "blocks": bi, "encodings": encodings,
                   "block_n": block_n, "point": float(point0), "digits": int(digits0)}
    return res


# ----------------------------------------------------------------------------------------------
# file names (mirrors SafeFileName in Mt5BotExport.mq5, for the consumer side)
# ----------------------------------------------------------------------------------------------
def fnv1a32(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    h = 0x811C9DC5
    for b in data:
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h


def _reserved(name):
    up = name.upper().split(".")[0]
    if up in ("CON", "PRN", "AUX", "NUL", ""):
        return True
    return len(up) == 4 and up[:3] in ("COM", "LPT") and up[3] in "123456789"


def safe_bars_file_name(symbol, force_hash=False):
    """File stem used by the exporter (without '.bars'). Characters outside [A-Za-z0-9._-] become
    '_' (one per UTF-16 code unit, like MQL5 strings); if anything was replaced, or the name ends
    with '.', is a Windows device name, or force_hash, '~' + 8 hex digits of FNV-1a(UTF-8) follow."""
    units = symbol.encode("utf-16-le")
    chars = []
    changed = bool(force_hash)
    for i in range(0, len(units), 2):
        u = units[i] | (units[i + 1] << 8)
        ch = chr(u) if u < 0xD800 or u > 0xDFFF else None
        if ch is not None and (ch.isascii() and (ch.isalnum() or ch in "._-")):
            chars.append(ch)
        else:
            chars.append("_")
            changed = True
    out = "".join(chars)
    if out == "":
        out, changed = "_", True
    if out.endswith(".") or _reserved(out):
        changed = True
    if changed:
        out += "~%08x" % fnv1a32(symbol)
    return out
