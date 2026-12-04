# -*- coding: utf-8 -*-
"""Independent check on real bars (discovery data, loader rules v5): a naive pure-python re-implementation of detection, classes and life, written from the addendum text, against the numba code."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np  # noqa: E402

from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_sloped import sloped as SL  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402


def naive(h, l, c, A):
    n = len(c)
    sh = [i for i in range(3, n - 3) if h[i] >= max(h[i - 3:i]) and h[i] >= max(h[i + 1:i + 4])]
    sl = [i for i in range(3, n - 3) if l[i] <= min(l[i - 3:i]) and l[i] <= min(l[i + 1:i + 4])]
    out, live, ended = [], None, -1
    for b in range(n):
        if live is not None:
            Ub = live["U0"] + live["su"] * (b - live["k0"])
            Lb = live["L0"] + live["sl"] * (b - live["k0"])
            if c[b] >= Ub + 0.25 * live["A"]:
                rs = 1
            elif c[b] <= Lb - 0.25 * live["A"]:
                rs = 2
            elif Ub <= Lb:
                rs = 4
            elif b - live["k0"] >= live["S"]:
                rs = 3
            else:
                rs = 0
            if rs:
                live["end"], live["reason"] = b, rs
                live, ended = None, b
        known_h = [p for p in sh if p + 3 <= b]
        known_l = [p for p in sl if p + 3 <= b]
        new = (b - 3 in known_h) or (b - 3 in known_l)
        if live is not None or ended == b or not new or len(known_h) < 2 or len(known_l) < 2:
            continue
        pts = sorted([(p, "H") for p in known_h[-2:]] + [(p, "L") for p in known_l[-2:]])
        if len({p for p, _ in pts}) < 4 or any(pts[i][1] == pts[i + 1][1] for i in range(3)):
            continue
        P1, P4 = pts[0][0], pts[3][0]
        if not (20 <= b - P1 <= 120) or not (A[b] > 0):
            continue
        (h1, h2), (l1, l2) = known_h[-2:], known_l[-2:]
        su, sl_ = (h[h2] - h[h1]) / (h2 - h1), (l[l2] - l[l1]) / (l2 - l1)
        U = lambda x: h[h2] + su * (x - h2)       # noqa: E731
        L = lambda x: l[l2] + sl_ * (x - l2)      # noqa: E731
        w0, w1 = U(P1) - L(P1), U(P4) - L(P4)
        if w1 < A[b] or w0 <= 0 or not (L(b) <= c[b] <= U(b)):
            continue
        S = P4 - P1
        cl = SL.classify(su * S / A[b], sl_ * S / A[b], w1 / w0)
        if cl == 0:
            continue
        live = {"k0": b, "S": S, "A": A[b], "su": su, "sl": sl_, "U0": U(b), "L0": L(b), "cls": cl, "end": -1, "reason": 0}
        out.append(live)
    return out


def main():
    st, _ = C.cost_tables()
    tot = 0
    for fn, tf in (("EURUSD", "H4"), ("XAUUSD", "H1"), ("US30", "D1")):
        try:
            u = H.load_unit(fn, tf)
        except Exception as e:                                      # noqa: BLE001
            print(fn, tf, "not loadable:", e)
            continue
        u = u.iloc[:30000]
        h, l, c = (u[k].to_numpy(np.float64) for k in ("high", "low", "close"))
        A = T.atr14(h, l, c)
        a = SL.detect(h, l, c, A)
        b = naive(h, l, c, A)
        assert len(b) == len(a["k0"]), (fn, tf, len(b), len(a["k0"]))
        for i, s in enumerate(b):
            assert s["k0"] == a["k0"][i] and s["cls"] == a["cls"][i] and s["end"] == a["end"][i] and s["reason"] == a["reason"][i], (fn, tf, i)
            assert abs(s["U0"] - a["U0"][i]) < 1e-9 and abs(s["L0"] - a["L0"][i]) < 1e-9
        print(fn, tf, "bars", len(c), "structures", len(b), "identical; classes", np.bincount(a["cls"], minlength=9)[1:].tolist())
        tot += len(b)
    print("total structures compared:", tot)


if __name__ == "__main__":
    main()
