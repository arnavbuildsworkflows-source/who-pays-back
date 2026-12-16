"""Allowlist of fields fixed at origination, so all are known at the decision date."""
import math
import re

import pandas as pd

# column -> provider's "not available" code (None where the guide defines none)
NUMERIC_MISSING = {
    "credit_score": 9999, "dti": 999, "ltv": 999, "cltv": 999, "mi_pct": 999,
    "interest_rate": None, "original_upb": None, "units": 99, "borrowers": 99,
}
CATEGORICAL_MISSING = {
    "first_time_buyer": "9", "occupancy": "9", "purpose": "9", "channel": "9",
    "property_type": "99",
}
NUMERIC = list(NUMERIC_MISSING)
CATEGORICAL = list(CATEGORICAL_MISSING)


NUMBER = re.compile(r"\s*[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?\s*")


def is_number(text: str) -> bool:
    """Empty, or a finite plain decimal. The preflight and the run share this rule."""
    return text == "" or (NUMBER.fullmatch(text) is not None and math.isfinite(float(text)))


def features(orig: pd.DataFrame) -> pd.DataFrame:
    """Return the allowlisted fields indexed by loan_id; anything else is left behind."""
    out = {}
    for name, code in NUMERIC_MISSING.items():
        bad = int((~orig[name].map(is_number)).sum())
        if bad:  # pandas' own message would echo a loan's value
            raise ValueError(f"{name} holds non-numeric text in {bad} rows")
        values = pd.to_numeric(orig[name].replace("", None)).astype(float)
        out[name] = values.mask(values == code) if code is not None else values
    for name, code in CATEGORICAL_MISSING.items():
        out[name] = orig[name].mask(orig[name].isin(["", code]))
    return pd.DataFrame(out).set_index(pd.Index(orig["loan_id"], name="loan_id"))
