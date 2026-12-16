import numpy as np
import pandas as pd

from who_pays_back.preprocess import Preprocessor


def train():
    return pd.DataFrame({"x": [1.0, 3.0, np.nan], "const": [5.0, 5.0, 5.0],
                         "c": ["a", "b", "b"]})


def test_statistics_come_from_training_only():
    prep = Preprocessor(["x", "const"], ["c"]).fit(train())
    before = (prep.medians.copy(), prep.means.copy(), prep.stds.copy(), list(prep.columns))
    prep.transform(pd.DataFrame({"x": [1e12], "const": [-1.0], "c": ["zzz"]}))
    assert prep.medians.equals(before[0]) and prep.means.equals(before[1])
    assert prep.stds.equals(before[2]) and prep.columns == before[3]


def test_values_match_hand_calculation():
    out = Preprocessor(["x", "const"], ["c"]).fit(train()).transform(train())
    # x imputed to median 2: values 1, 3, 2; mean 2, population sd sqrt(2/3)
    assert np.allclose(out["x"], np.array([-1, 1, 0]) / np.sqrt(2 / 3))
    assert out["x_missing"].std(ddof=0) > 0
    assert "const" not in out and "c=a" not in out  # zero variance / reference level
    assert out.notna().all().all()


def test_unknown_category_maps_to_reference():
    prep = Preprocessor([], ["c"]).fit(train())
    out = prep.transform(pd.DataFrame({"c": ["new", "a"]}))
    assert (out.iloc[0] == out.iloc[1]).all()
