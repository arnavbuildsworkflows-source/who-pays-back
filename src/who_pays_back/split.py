"""Chronological cohorts by first payment month (YYYYMM, ranges inclusive)."""
import pandas as pd


def split(labels: pd.DataFrame, train, validation, test):
    """Keep training labels known by the validation start, validation by the test start."""
    ranges = {"train": train, "validation": validation, "test": test}
    if not (train[0] <= train[1] < validation[0] <= validation[1] < test[0] <= test[1]):
        raise ValueError("cohort ranges must be ordered and disjoint")
    known_by = {"train": validation[0], "validation": test[0]}
    parts, dropped = {}, {}
    for name, (start, end) in ranges.items():
        part = labels[labels["first_payment"].between(start, end)]
        if name in known_by:
            available = part["label_available"] <= known_by[name]
            dropped[name] = int((~available).sum())
            part = part[available]
        if part.empty:
            raise ValueError(f"{name} cohort is empty")
        parts[name] = part.sort_values(["first_payment", "loan_id"]).reset_index(drop=True)
    return parts, dropped
