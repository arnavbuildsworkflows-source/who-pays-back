"""Tree settings are chosen on the validation cohort only; the test set is not an input.

The logistic model has no tuned setting. Rule: highest validation AUC; a tie goes to
the setting listed first, so list the simplest settings first.
"""
import json
from pathlib import Path

import pandas as pd
from riskcore.validate import auc

from who_pays_back.tree import TreePD

GRID = [{"max_depth": d, "min_leaf": m} for d in (2, 3, 4, 5, 6) for m in (500, 200, 100)]


def tune(train: pd.DataFrame, validation: pd.DataFrame, numeric, categorical, grid, path) -> dict:
    results = []
    for setting in grid:
        model = TreePD(numeric, categorical, **setting).fit(train)
        score = auc(validation["defaulted"], model.predict(validation))
        if score is None:
            raise ValueError("validation cohort needs both outcomes")
        results.append({**setting, "validation_auc": score})
    best = max(range(len(grid)), key=lambda i: (results[i]["validation_auc"], -i))
    record = {"rule": "highest validation AUC, ties to the first listed", "chosen": grid[best],
              "results": results}
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(record, indent=2) + "\n")
    return record
