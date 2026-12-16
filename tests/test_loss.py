import pandas as pd
import pytest

from who_pays_back.loss import losses


def test_two_loans_of_80_and_20_total_100():
    pd_scores = pd.Series([0.2, 0.05], index=["a", "b"])
    ead = pd.Series([1000.0, 1000.0], index=["a", "b"])
    out = losses(pd_scores, ead, [1, 10], lgd=0.4)
    assert out["total"] == pytest.approx(100.0)
    assert out["by_bucket"][0] == pytest.approx(80.0) and out["by_bucket"][9] == pytest.approx(20.0)
    assert len(out["by_bucket"]) == 10 and sum(out["by_bucket"]) == pytest.approx(out["total"])
    assert out["lgd"] == 0.4 and out["currency"] == "USD"


def test_misaligned_rows_raise():
    with pytest.raises(ValueError):
        losses(pd.Series([0.1], index=["a"]), pd.Series([1.0], index=["b"]), [1])
