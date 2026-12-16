"""Imputation, one-hot coding and standardisation learned from training rows only.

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
        self.levels = {
            c: sorted(train[c].fillna(MISSING).unique())[1:] for c in self.categorical
        }
        design = self._design(train)
        stds = design.std(ddof=0)
        self.columns = [c for c in design.columns if stds[c] > 1e-12]
        self.means, self.stds = design[self.columns].mean(), stds[self.columns]
        return self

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
