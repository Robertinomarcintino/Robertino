# -*- coding: utf-8 -*-
"""s3at: frozen hashes (addendum 11 asserted next to the s3as ones of common_st) and run constants."""
from __future__ import annotations

import hashlib
from pathlib import Path

from research.p3_settle import common_st as CS

ADDENDUM11 = CS.MT5 / "library" / "00_phase3_programme_addendum11.md"
ADDENDUM11_SHA = "efac667d97179a495f3a0d85f85df50ed8484435301bab2c0d2e96c4ad35b7f9"
DATA_HASH_PREFIX = "ef36f95c383a8610"
READINGS = Path(__file__).resolve().parent / "readings_3at.txt"
FAMILY = "s3at_stop_target_be"


def assert_frozen_at() -> dict:
    a = hashlib.sha256(ADDENDUM11.read_bytes()).hexdigest()
    assert a == ADDENDUM11_SHA, "addendum 11 hash %s" % a
    h = CS.assert_frozen()                                    # addendum 10, M1 rules string, boundary file, data hash
    assert h["m1_data_hash"].startswith(DATA_HASH_PREFIX), "data hash %s" % h["m1_data_hash"]
    h["addendum11_sha256"] = a
    h["readings_3at_sha256"] = hashlib.sha256(READINGS.read_bytes()).hexdigest()
    return h
