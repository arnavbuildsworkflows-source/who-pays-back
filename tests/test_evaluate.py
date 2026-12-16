import numpy as np
import pandas as pd
import pytest

from who_pays_back.evaluate import assess, compare
from who_pays_back.logistic import LogisticPD


def scored(seed=0, n=400):
    rng = np.random.default_rng(seed)
    ids = [f"l{i}" for i in range(n)]
    p = pd.Series(rng.uniform(0.01, 0.6, n), index=ids)
    y = pd.Series((rng.uniform(size=n) < p).astype(int), index=ids)
    return p, y


def test_assessment_is_internally_consistent():
    p, y = scored()
    out = assess("m", p, p, y, pd.Series(1000.0, index=y.index))
    assert out["psi"] == pytest.approx(0.0)
    assert out["buckets"]["n"].sum() == len(y)
    assert out["gini"] == pytest.approx(2 * out["auc"] - 1)
    assert out["el"]["total"] == pytest.approx(0.35 * 1000 * p.sum())
    assert len(out["holm_p"]) == 10 and out["scorecard"].model == "m"


def test_compare_realigns_by_loan_id_or_fails():
    p, y = scored()
    ead = pd.Series(1000.0, index=y.index)
    shuffled = p.sample(frac=1.0, random_state=1)
    table = compare({"a": (p, p), "b": (p, shuffled)}, y, ead)
    assert table["a"]["auc"] == table["b"]["auc"] and table["a"]["el"] == table["b"]["el"]
    with pytest.raises(ValueError):
        compare({"a": (p, p.iloc[1:])}, y, ead)


def test_model_validate_returns_the_shared_scorecard():
    rng = np.random.default_rng(3)
    x = rng.normal(size=600)
    y = (rng.uniform(size=600) < 1 / (1 + np.exp(1.5 - 1.5 * x))).astype(int)
    frame = pd.DataFrame({"x": x, "defaulted": y})
    model = LogisticPD(["x"], []).fit(frame)
    card = model.validate(frame)
    assert card.model == "logistic" and len(card.tests) == 12
