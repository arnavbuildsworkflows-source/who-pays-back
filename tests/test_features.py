"""SYNTHETIC rows only."""
import numpy as np
import pandas as pd

from who_pays_back.features import CATEGORICAL, NUMERIC, features


def orig():
    row = {name: "1" for name in NUMERIC} | {name: "P" for name in CATEGORICAL}
    missing = row | {"credit_score": "9999", "dti": "999", "ltv": "999", "cltv": "999",
                     "mi_pct": "999", "units": "99", "borrowers": "99", "occupancy": "9",
                     "property_type": "99", "first_time_buyer": "9", "channel": "9",
                     "purpose": "9"}
    return pd.DataFrame([{"loan_id": "a", **row, "defaulted": "1", "zero_balance_code": "09"},
                         {"loan_id": "b", **missing, "defaulted": "0", "zero_balance_code": ""}])


def test_only_allowlisted_fields_survive_injection():
    out = features(orig())
    assert list(out.columns) == NUMERIC + CATEGORICAL
    assert out.index.tolist() == ["a", "b"]


def test_provider_missing_codes_become_missing():
    out = features(orig())
    assert out.loc["a"].notna().all()
    gaps = out.loc["b"]
    for name in ("credit_score", "dti", "ltv", "cltv", "mi_pct", "units", "borrowers",
                 "occupancy", "property_type", "first_time_buyer", "channel", "purpose"):
        assert pd.isna(gaps[name]), name
    assert out["interest_rate"].dtype == np.float64
