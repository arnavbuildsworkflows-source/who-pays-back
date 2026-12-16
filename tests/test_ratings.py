import pytest

from who_pays_back.ratings import scorecard_from


def rating(auc=0.75, fails=0, psi=0.05, missing=0):
    verdicts = ["fail"] * fails + ["unavailable"] * missing
    verdicts += ["pass"] * (10 - len(verdicts))
    return scorecard_from("m", auc, verdicts, [0.5] * 10, psi).rating


@pytest.mark.parametrize("kwargs,expected", [
    ({}, "pass"), ({"auc": 0.70}, "pass"), ({"auc": 0.6999}, "fail"),
    ({"psi": 0.0999}, "pass"), ({"psi": 0.10}, "watch"), ({"psi": 0.25}, "watch"),
    ({"psi": 0.2501}, "fail"), ({"fails": 1}, "watch"), ({"fails": 2}, "watch"),
    ({"fails": 3}, "fail"), ({"fails": 3, "psi": 0.15}, "fail"),
    ({"missing": 1}, "watch"), ({"auc": None}, "watch"), ({"psi": None}, "watch"),
])
def test_prd_thresholds(kwargs, expected):
    assert rating(**kwargs) == expected


def test_scorecard_lists_auc_psi_and_ten_buckets():
    card = scorecard_from("m", 0.8, ["pass"] * 10, [0.3] * 10, 0.0)
    assert [t.name for t in card.tests] == ["auc", "psi"] + [f"bucket_{i}" for i in range(1, 11)]
