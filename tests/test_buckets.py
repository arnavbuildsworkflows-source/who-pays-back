import numpy as np
import pytest

from who_pays_back.buckets import assign, bucket_table, edges, holm


def test_edges_are_training_deciles_and_ties_go_up():
    cuts = edges(np.arange(101) / 100)
    assert np.allclose(cuts, np.arange(1, 10) / 10)
    assert assign([0.0, 0.0999, 0.1, 0.9, 1.0], cuts).tolist() == [1, 1, 2, 10, 10]


def test_table_counts_reconcile_and_empty_buckets_are_flagged():
    cuts = np.arange(1, 10) / 10
    table = bucket_table(cuts, [0.05] * 20 + [0.95] * 2, [1] + [0] * 19 + [1, 1])
    assert table["n"].sum() == 22 and table["b"].tolist() == list(range(1, 11))
    first = table.iloc[0]
    assert first["pd_mean"] == pytest.approx(0.05) and first["default_rate"] == 0.05
    assert first["binom_p"] == pytest.approx(1.0) and first["verdict"] == "pass"
    # Wilson 95% for 1 of 20, computed by hand: 0.0089 to 0.2361
    assert first["ci"] == pytest.approx((0.00888, 0.23613), abs=1e-4)
    assert table.iloc[1]["verdict"] == "unavailable" and table.iloc[1]["binom_p"] is None


def test_binomial_rejection_is_exact():
    table = bucket_table(np.arange(1, 10) / 10, [0.05] * 10, [1] * 10)
    assert table.iloc[0]["binom_p"] == pytest.approx(0.05**10, rel=1e-6)
    assert table.iloc[0]["verdict"] == "fail"


def test_holm_hand_example_and_missing_values():
    got = holm([0.01, 0.04, None, 0.03, 0.005])
    assert got[2] is None
    assert [got[i] for i in (0, 1, 3, 4)] == pytest.approx([0.03, 0.06, 0.06, 0.02])
    assert holm([0.9, 0.8]) == [1.0, 1.0]
