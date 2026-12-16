"""Chronological cohorts by first payment month (YYYYMM, ranges inclusive)."""
import pandas as pd

from who_pays_back.labels import add_months

# A loan is decided about two months before its first payment (assumption).
ORIGINATION_LEAD = 2


def split(labels: pd.DataFrame, train, validation, test):
    """Keep only labels known when the next cohort's first loans were decided."""
    ranges = {"train": train, "validation": validation, "test": test}
    if not (train[0] <= train[1] < validation[0] <= validation[1] < test[0] <= test[1]):
        raise ValueError("cohort ranges must be ordered and disjoint")
    known_by = {"train": add_months(validation[0], -ORIGINATION_LEAD),
                "validation": add_months(test[0], -ORIGINATION_LEAD)}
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
