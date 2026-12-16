import copy
import json
from pathlib import Path

import jsonschema
import pytest

SCHEMA = json.loads((Path(__file__).parents[1] / "web" / "scene2_credit.schema.json").read_text())


def valid():
    bucket = {"n": 1, "pd_mean": 0.1, "default_rate": 0.0, "ci": [0.0, 0.8], "binom_p": 1.0,
              "verdict": "pass"}
    return {
        "meta": {"schema": "scene2_credit/1.0", "repo": "r", "version": "demo", "commit": "abc1234",
                 "generated": "2026-12-15", "source": "SYNTHETIC", "note": "sample"},
        "loans": [{"pd": 0.1, "bucket": 1, "defaulted": 0, "vintage": 2017}],
        "buckets": [{"b": i, **bucket} for i in range(1, 11)],
        "metrics": {"auc": 0.7, "ks": 0.3, "psi": 0.01, "challenger_auc": 0.6,
                    "train_period": "2009-2013", "test_period": "2017-2017"},
        "el": {"total": 1.0, "by_bucket": [{"b": i, "el": 0.1} for i in range(1, 11)]},
        "headline": "h",
    }


def test_minimal_object_passes():
    jsonschema.validate(valid(), SCHEMA)


@pytest.mark.parametrize("break_it", [
    lambda d: d.pop("headline"),
    lambda d: d["loans"][0].update(loan_id="x"),
    lambda d: d["loans"][0].update(pd=1.5),
    lambda d: d["buckets"][0].update(pd_mean=None),
    lambda d: d["buckets"][0].update(holm_p=0.5),
    lambda d: d["meta"].update(extra=1),
])
def test_invalid_objects_fail(break_it):
    document = copy.deepcopy(valid())
    break_it(document)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(document, SCHEMA)
