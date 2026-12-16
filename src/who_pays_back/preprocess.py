"""Imputation, one-hot coding and standardisation learned from training rows only.

Columns with no training gaps are still filled with the training median; `issues`
counts those cells and unseen categories so a run can report them.

The first category (sorted, missing counted as its own level) is the reference, and
categories unseen in training are coded like the reference.
"""
import pandas as pd

MISSING = "(missing)"


class Preprocessor:
    def __init__(self, numeric: list[str], categorical: list[str]):
        self.numeric, self.categorical = list(numeric), list(categorical)

    def fit(self, train: pd.DataFrame) -> "Preprocessor":
        self.medians = train[self.numeric].median().fillna(0.0)
        self.flagged = [c for c in self.numeric if train[c].isna().any()]
        self.seen = {c: sorted(train[c].fillna(MISSING).unique()) for c in self.categorical}
        self.levels = {c: values[1:] for c, values in self.seen.items()}
        design = self._design(train)
        stds = design.std(ddof=0)
        self.columns = [c for c in design.columns if stds[c] > 1e-12]
        self.means, self.stds = design[self.columns].mean(), stds[self.columns]
        return self

    def issues(self, frame: pd.DataFrame) -> dict:
        gaps = {c: int(frame[c].isna().sum()) for c in self.numeric if c not in self.flagged}
        unseen = {c: int((~frame[c].fillna(MISSING).isin(self.seen[c])).sum())
                  for c in self.categorical}
        return {"imputed_without_indicator": {c: n for c, n in gaps.items() if n},
                "unseen_as_reference": {c: n for c, n in unseen.items() if n}}

    def _design(self, frame: pd.DataFrame) -> pd.DataFrame:
        out = {c: frame[c].fillna(self.medians[c]).astype(float) for c in self.numeric}
        for c in self.flagged:
            out[f"{c}_missing"] = frame[c].isna().astype(float)
        for c, levels in self.levels.items():
            values = frame[c].fillna(MISSING)
            for level in levels:
                out[f"{c}={level}"] = (values == level).astype(float)
        return pd.DataFrame(out, index=frame.index)

    def transform(self, frame: pd.DataFrame) -> pd.DataFrame:
        return (self._design(frame)[self.columns] - self.means) / self.stds
