import numpy as np
import pandas as pd

from who_pays_back.tree import TreePD, _best_split, split_gain


def frame(x, y, z=None):
    return pd.DataFrame({"x": x, "z": z if z is not None else [1.0] * len(y), "defaulted": y})


def test_threshold_separates_pure_groups():
    train = frame([1.0, 2, 3, 4], [0, 0, 1, 1])
    model = TreePD(["x", "z"], [], max_depth=3, min_leaf=1).fit(train)
    assert model.predict(train).tolist() == [0.0, 0.0, 1.0, 1.0]


def test_depth_zero_and_constant_features_return_parent_rate():
    train = frame([1.0, 2, 3, 4], [0, 1, 1, 1])
    assert np.allclose(TreePD(["x"], [], 0, 1).fit(train).predict(train), 0.75)
    assert np.allclose(TreePD(["z"], [], 5, 1).fit(train).predict(train), 0.75)


def test_minimum_leaf_is_respected():
    rng = np.random.default_rng(1)
    train = frame(rng.normal(size=200), rng.integers(0, 2, 200), rng.normal(size=200))
    model = TreePD(["x", "z"], [], max_depth=8, min_leaf=25).fit(train)
    assert min(model.leaf_sizes()) >= 25 and sum(model.leaf_sizes()) == 200


def test_ties_take_the_first_column():
    x = [1.0, 2, 3, 4]
    model = TreePD(["x", "z"], [], 1, 1).fit(frame(x, [0, 0, 1, 1], x))
    assert model.root.column == "x"


def test_fast_split_search_matches_brute_force():
    rng = np.random.default_rng(7)
    x, y = rng.integers(0, 12, 60).astype(float), rng.integers(0, 2, 60).astype(float)
    cuts = [(a + b) / 2 for a, b in zip(np.unique(x)[:-1], np.unique(x)[1:])]
    brute = max(split_gain(y, x <= t) for t in cuts if 5 <= (x <= t).sum() <= 55)
    gain, threshold = _best_split(x, y, 5)
    assert np.isclose(gain, brute) and np.isclose(split_gain(y, x <= threshold), brute)
