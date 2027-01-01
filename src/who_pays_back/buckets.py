"""Ten PD buckets with cut points frozen on training scores.

A score equal to a cut point goes to the upper bucket, as in riskcore PSI. Tied
training scores can leave buckets empty; those are reported as unavailable.
"""
import numpy as np
import pandas as pd
from riskcore.dist import quantile
from riskcore.validate import binomial_calibration, wilson_interval

N_BUCKETS = 10


def edges(train_pd) -> np.ndarray:
    return np.array([quantile(train_pd, k / N_BUCKETS) for k in range(1, N_BUCKETS)])


def assign(pd_scores, cuts) -> np.ndarray:
    return np.searchsorted(cuts, np.asarray(pd_scores, dtype=float), side="right") + 1


def bucket_table(cuts, pd_scores, defaulted, grouped_by=None) -> pd.DataFrame:
    """Calibration by bucket. `grouped_by` keeps each loan in the bucket of another score, so that an
    adjusted score is tested on the same ten groups of loans as the original."""
    scores, y = np.asarray(pd_scores, dtype=float), np.asarray(defaulted, dtype=int)
    bucket = assign(scores if grouped_by is None else grouped_by, cuts)
    rows = []
    for b in range(1, N_BUCKETS + 1):
        mask = bucket == b
        n, k = int(mask.sum()), int(y[mask].sum())
        mean = float(scores[mask].mean()) if n else None
        test = binomial_calibration(k, n, mean if n else 0.0)
        rows.append({
            "b": b, "n": n, "defaults": k, "pd_mean": mean,
            "default_rate": k / n if n else None, "ci": wilson_interval(k, n),
            "binom_p": test.p_value, "verdict": test.verdict,
        })
    return pd.DataFrame(rows, dtype=object)


def holm(p_values: list) -> list:
    """Holm step-down adjusted p-values; None entries are not part of the family."""
    ranked = sorted((p, i) for i, p in enumerate(p_values) if p is not None)
    out, running = [None] * len(p_values), 0.0
    for rank, (p, i) in enumerate(ranked):
        running = max(running, min(1.0, (len(ranked) - rank) * p))
        out[i] = running
    return out
