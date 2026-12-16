import numpy as np
import pandas as pd
import pytest

from who_pays_back.logistic import FitError, LogisticPD


def frame(x, y):
    return pd.DataFrame({"x": x, "defaulted": y}, index=[f"l{i}" for i in range(len(y))])


def test_intercept_only_gives_the_default_rate():
    train = frame([1.0] * 10, [1, 1] + [0] * 8)
    pd_hat = LogisticPD(["x"], []).fit(train).predict(train)
    assert np.allclose(pd_hat, 0.2) and pd_hat.index.equals(train.index)


def test_saturated_binary_model_reproduces_group_rates():
    train = frame([0.0] * 10 + [1.0] * 10, [1] + [0] * 9 + [1] * 6 + [0] * 4)
    model = LogisticPD(["x"], []).fit(train)
    got = model.predict(frame([0.0, 1.0], [0, 0]))
    assert np.allclose(got, [0.1, 0.6], atol=1e-6)


def test_separation_and_one_class_fail_visibly():
    with pytest.raises(FitError):
        LogisticPD(["x"], []).fit(frame([0.0] * 5 + [1.0] * 5, [0] * 5 + [1] * 5))
    with pytest.raises(FitError):
        LogisticPD(["x"], []).fit(frame([0.0, 1.0], [0, 0]))
