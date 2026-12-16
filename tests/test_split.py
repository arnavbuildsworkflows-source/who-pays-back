import pandas as pd
import pytest

from who_pays_back.split import split


def loans():
    rows = [("a", 201001, 201207), ("b", 201101, 201307), ("late", 201112, 201406),
            ("v", 201401, 201607), ("vlate", 201412, 201706), ("t", 201701, 201907)]
    return pd.DataFrame(rows, columns=["loan_id", "first_payment", "label_available"])


def test_labels_must_be_known_at_each_forecast_date():
    parts, dropped = split(loans(), train=(201001, 201112), validation=(201401, 201412),
                           test=(201701, 201712))
    assert parts["train"]["loan_id"].tolist() == ["a", "b"]  # "late" known 201406
    assert parts["validation"]["loan_id"].tolist() == ["v"]  # "vlate" known 201706
    assert parts["test"]["loan_id"].tolist() == ["t"]
    assert dropped == {"train": 1, "validation": 1}


def test_overlapping_or_unordered_ranges_raise():
    with pytest.raises(ValueError):
        split(loans(), (201001, 201401), (201401, 201412), (201701, 201712))
    with pytest.raises(ValueError):
        split(loans(), (201001, 201112), (201701, 201712), (201401, 201412))


def test_empty_cohort_raises():
    with pytest.raises(ValueError):
        split(loans(), (201001, 201112), (201401, 201412), (201801, 201812))


def test_labels_must_be_known_at_origination_two_months_before_first_payment():
    frame = loans()
    frame.loc[len(frame)] = ["edge_in", 201001, 201311]
    frame.loc[len(frame)] = ["edge_out", 201001, 201312]
    parts, _ = split(frame, (201001, 201112), (201401, 201412), (201701, 201712))
    kept = parts["train"]["loan_id"].tolist()
    assert "edge_in" in kept and "edge_out" not in kept
