import pytest

from who_pays_back.tree import gini_impurity, split_gain


def test_hand_calculated_impurity_and_gain():
    assert gini_impurity([1, 1, 0, 0]) == 0.5
    assert gini_impurity([1, 1, 1]) == 0.0
    assert split_gain([1, 1, 0, 0], [True, True, False, False]) == 0.5
    # left {1}: 0; right {1,0,0}: 4/9; weighted 1/3, so gain 1/2 - 1/3
    assert split_gain([1, 1, 0, 0], [True, False, False, False]) == pytest.approx(1 / 6)


def test_empty_side_has_no_gain():
    assert split_gain([1, 0], [True, True]) == 0.0
