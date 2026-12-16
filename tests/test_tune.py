import json

import numpy as np
import pandas as pd

from who_pays_back.tune import tune


def frame(seed, n=600):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=n)
    y = (rng.uniform(size=n) < np.where(x > 0, 0.6, 0.05)).astype(int)
    return pd.DataFrame({"x": x, "defaulted": y})


def test_choice_is_recorded_and_ties_prefer_the_earlier_setting(tmp_path):
    grid = [{"max_depth": 0, "min_leaf": 50}, {"max_depth": 1, "min_leaf": 50},
            {"max_depth": 1, "min_leaf": 40}]
    path = tmp_path / "choice.json"
    record = tune(frame(1), frame(2), ["x"], [], grid, path)
    assert record["chosen"] == grid[1]
    assert [r["validation_auc"] for r in record["results"]][0] == 0.5
    assert json.loads(path.read_text()) == record
