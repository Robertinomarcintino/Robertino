# -*- coding: utf-8 -*-
"""The engine's kernel against the earlier tracks' kernel (research/p3_videoset/kernel.py) on the same fixture events (every 40th bar, alternating sides: a FIXTURE, not a strategy) on real discovery bars
of three instruments / bar sizes. Both must give the same trades (entry and exit bars, prices, reasons, R) wherever the engine's mechanics are the earlier ones: market entry at the next open, ATR stop
from the fill, exit at the open after the opposite event, reversal at that open, one position, the entry-hour spread test, a bar limit. Only equality is asserted; no figure is printed."""
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import kernel as K  # noqa: E402
from research.p3_videoset import data as DT  # noqa: E402
from research.p3_videoset import defs as D0  # noqa: E402
from research.p3_videoset import kernel as K0  # noqa: E402
from research.p3_videoset import sim as SM0  # noqa: E402

PAIRS = [("EURUSD", "D1"), ("XAUUSD", "H4"), ("NAS100", "H1")]


@pytest.mark.parametrize("sym,tf", PAIRS)
@pytest.mark.parametrize("every", [40, 7])
def test_kernel_equals_the_earlier_kernel_on_fixture_events(sym, tf, every):
    u = DT.prep(sym, tf)
    n = len(u.t)
    idx = np.arange(40, n - 1, every)
    side = np.where((np.arange(len(idx)) % 2) == 0, 1, -1).astype(np.int64)
    lo, sh = np.zeros(n, bool), np.zeros(n, bool)
    lo[idx[side > 0]] = True
    sh[idx[side < 0]] = True
    A = np.where(np.isfinite(u.A) & (u.A > 0), u.A, np.nan)
    m = len(idx)
    sig = {"sig_i": idx.astype(np.int64), "side": side, "A": A[idx], "ent_px": np.full(m, np.nan), "sdist": np.full(m, 1.5), "stop_px": np.full(m, np.nan), "maxb": np.full(m, 300, np.int64),
           "etype": D0.ET_MARKET, "xmode": D0.XM_SIG, "xl": sh.copy(), "xs": lo.copy(), "ecl": np.full(n, np.nan)}      # a long exits on the opposite (short) event and the other way round
    res = K0.run(u.o, u.h, u.l, u.c, u.sp, u.ok, sig)
    old = SM0.trades(sig, res, u.comm)
    new = K.run(u.o, u.h, u.l, u.c, u.sp, u.ok, A, lo, sh, np.zeros(n, bool), np.zeros(n, bool), comm=u.comm, stop_mult=1.5, max_bars=300)
    assert len(old["r"]) > 5
    assert len(new["r"]) == len(old["r"])
    for k_old, k_new in (("sig_i", "sig_i"), ("side", "side"), ("ie", "ie"), ("ix", "ix"), ("reason", "reason")):
        assert (np.asarray(old[k_old]) == np.asarray(new[k_new])).all(), k_old
    assert np.allclose(old["fill"], new["fill"], rtol=0, atol=1e-12)
    assert np.allclose(old["exit_px"], new["exit_px"], rtol=0, atol=1e-12)
    assert np.allclose(old["r"], new["r"], rtol=0, atol=1e-12)
    assert (np.asarray(old["held"]) == np.asarray(new["held"])).all()
