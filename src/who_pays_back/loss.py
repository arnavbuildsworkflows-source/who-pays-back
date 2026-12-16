"""Expected loss. EAD is the original balance (USD), known at the decision date.

LGD is a fixed assumption, not estimated from recoveries.
"""
import numpy as np
import pandas as pd
from riskcore.metrics import expected_loss

from who_pays_back.buckets import N_BUCKETS

ASSUMED_LGD = 0.35


def losses(pd_scores: pd.Series, ead: pd.Series, buckets, lgd: float = ASSUMED_LGD) -> dict:
    if not pd_scores.index.equals(ead.index) or len(buckets) != len(pd_scores):
        raise ValueError("PD, EAD and bucket rows do not line up")
    each = expected_loss(pd_scores.to_numpy(), lgd, ead.to_numpy())
    by_bucket = np.bincount(np.asarray(buckets) - 1, weights=each, minlength=N_BUCKETS)
    return {"total": float(each.sum()), "by_bucket": by_bucket.tolist(),
            "lgd": lgd, "currency": "USD"}


def basis(lgd: float) -> str:
    return f"Expected loss is 24-month PD x assumed LGD {lgd:.0%} x original balance (USD)."
