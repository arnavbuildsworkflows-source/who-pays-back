"""One assessment of a fitted model on held-out rows. Nothing here retunes a model."""
import pandas as pd
from riskcore.validate import auc, gini, ks, psi

from who_pays_back.buckets import assign, bucket_table, edges, holm
from who_pays_back.loss import ASSUMED_LGD, losses
from who_pays_back.ratings import scorecard_from


def assess(name: str, train_pd: pd.Series, test_pd: pd.Series, y: pd.Series, ead: pd.Series,
           lgd: float = ASSUMED_LGD) -> dict:
    """Bucket edges come from training scores only."""
    if not test_pd.index.equals(y.index):
        raise ValueError("scores and outcomes do not line up")
    cuts = edges(train_pd)
    table = bucket_table(cuts, test_pd, y)
    result = {"auc": auc(y, test_pd), "gini": gini(y, test_pd), "ks": ks(y, test_pd),
              "psi": psi(train_pd, test_pd, cuts), "edges": cuts.tolist(), "buckets": table,
              "holm_p": holm(table["binom_p"].tolist()),
              "el": losses(test_pd, ead, assign(test_pd, cuts), lgd)}
    result["scorecard"] = scorecard_from(
        name, result["auc"], table["verdict"].tolist(), table["binom_p"].tolist(), result["psi"]
    )
    return result


def compare(predictions: dict, y: pd.Series, ead: pd.Series, lgd: float = ASSUMED_LGD) -> dict:
    """predictions maps model name to (train scores, test scores); test rows align by id."""
    out = {}
    for name, (train_pd, test_pd) in predictions.items():
        if not test_pd.index.is_unique or set(test_pd.index) != set(y.index):
            raise ValueError(f"{name} was not scored on the same loans")
        out[name] = assess(name, train_pd, test_pd.reindex(y.index), y, ead, lgd)
    return out


def validate_model(model, test: pd.DataFrame):
    """Scorecard for a fitted model; `test` carries `defaulted` and `original_upb`."""
    ead = test["original_upb"] if "original_upb" in test else pd.Series(1.0, index=test.index)
    return assess(model.name, model.train_pd, model.predict(test), test["defaulted"], ead)[
        "scorecard"
    ]
