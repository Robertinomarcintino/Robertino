# -*- coding: utf-8 -*-
"""DEV-2B helpers on made-up numbers (no market data)."""
import numpy as np
import pytest

from research.p3_exact_audit import dev2b_bench as B


def test_list_is_v2_alone_under_its_addendum():
    h = B.build_list()
    assert h["n_units"] == 1 and h["units"][0]["unit_id"] == B.V2_ID and h["addendum"] == B.ADDENDUM


def test_p_upper_counts_sets_at_or_above_and_ignores_nan():
    s = np.array([0.1, 0.2, 0.3, np.nan, 0.5])
    assert B.p_upper(s, 0.3) == pytest.approx((1 + 2) / (1 + 4))
    assert B.p_upper(s, 0.6) == pytest.approx(1 / 5)
    assert B.p_upper(s, -1.0) == pytest.approx(5 / 5)


def test_combine_weights_the_zone_means_by_their_trade_counts():
    per = {2: {"n": np.array([10, 0]), "mean": np.array([0.2, np.nan])}, 3: {"n": np.array([30, 5]), "mean": np.array([-0.1, 0.4])}}
    c = B.combine(per)
    assert c[0] == pytest.approx((10 * 0.2 + 30 * -0.1) / 40) and c[1] == pytest.approx(0.4)
