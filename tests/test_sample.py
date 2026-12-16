import pandas as pd
import pytest

from who_pays_back.sample import public_sample


def rows(n):
    return pd.DataFrame({"pd": [0.1] * n, "bucket": [1] * n,
                         "defaulted": [i % 2 for i in range(n)], "vintage": [2017] * n})


def test_cap_seed_and_determinism():
    assert len(public_sample(rows(10), synthetic=True)) == 10
    a = public_sample(rows(5000), synthetic=True)
    b = public_sample(rows(5000), synthetic=True)
    assert len(a) == 2000 and a == b
    assert public_sample(rows(5000), synthetic=True, seed=1) != a


def test_identifiers_and_real_rows_are_refused():
    with pytest.raises(ValueError):
        public_sample(rows(3).assign(loan_id="X"), synthetic=True)
    with pytest.raises(PermissionError):
        public_sample(rows(3), synthetic=False)
