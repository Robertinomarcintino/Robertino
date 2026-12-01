"""Window boundaries for every window of PREREG 4 / 16.1.  Sealed windows (vault, test, holdout) are
flagged; only `evalcore` with allow_sealed=True (called from gate.py) may load them."""
from __future__ import annotations

from . import pairs as pr

SEALED = {"vault", "test", "holdout"}
OPEN = {"train", "validation"}


def bounds(sp: dict, window: str) -> dict:
    """entry-bar index range [lo,hi), cut timestamp (None = read to the series end), embargo timestamp (entries
    must have fill-bar ts >= emb), window ts range [w0,w1), prev_lo (earliest entry index returned), sealed."""
    track = sp["track"]
    sig = pr.signal_ns(pr.PAIRS[sp["pair"]])
    n = int(sp["n_entry"])
    if window == "train":
        b = dict(lo=sp["i_warm"], hi=sp["i_train_end"], end_ts=sp["t_train_end"], emb=-1,
                 w0=sp["t_warm"], w1=sp["t_train_end"], prev_lo=sp["i_warm"])
    elif window == "validation":
        b = dict(lo=sp["i_train_end"], hi=sp["i_val_end"], end_ts=sp["t_val_end"], emb=sp["t_train_end_embargo_until"],
                 w0=sp["t_train_end"], w1=sp["t_val_end"], prev_lo=sp["i_warm"])
    elif window == "vault" and track in ("D", "H"):
        b = dict(lo=sp["i_val_end"], hi=sp["i_vault_end"], end_ts=sp["t_vault_end"], emb=sp["t_val_end_embargo_until"],
                 w0=sp["t_val_end"], w1=sp["t_vault_end"], prev_lo=sp["i_val_end"])
    elif window == "test" and track in ("D", "H"):
        b = dict(lo=sp["i_vault_end"], hi=n, end_ts=None, emb=sp["t_vault_end"] + sig,
                 w0=sp["t_vault_end"], w1=sp["last_ts"] + 1, prev_lo=sp["i_vault_end"])
    elif window == "holdout" and track == "M":
        b = dict(lo=sp["i_val_end"], hi=n, end_ts=None, emb=sp["t_val_end_embargo_until"],
                 w0=sp["t_val_end"], w1=sp["last_ts"] + 1, prev_lo=sp["i_val_end"])
    else:
        raise ValueError(f"window '{window}' does not exist for track {track}")
    b = {k: (int(v) if v is not None else None) for k, v in b.items()}
    b["sealed"] = window in SEALED
    b["window"] = window
    return b
