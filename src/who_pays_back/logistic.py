"""Logistic regression champion."""
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from riskcore.models import RiskModel
from riskcore.report import Scorecard

from who_pays_back.evaluate import validate_model
from who_pays_back.preprocess import Preprocessor


class FitError(RuntimeError):
    pass


def _dependent(design: pd.DataFrame) -> list[str]:
    """Columns that are linear combinations of the columns before them."""
    r = np.linalg.qr(design.to_numpy(), mode="r")
    small = np.abs(np.diag(r)) <= 1e-8 * np.sqrt(len(design))
    return list(design.columns[: len(small)][small]) + list(design.columns[len(small):])


class LogisticPD(RiskModel):
    name = "logistic"

    def __init__(self, numeric: list[str], categorical: list[str]):
        self.prep = Preprocessor(numeric, categorical)

    def _design(self, X: pd.DataFrame) -> pd.DataFrame:
        design = self.prep.transform(X).drop(columns=self.dropped)
        design.insert(0, "const", 1.0)
        return design

    def fit(self, train: pd.DataFrame) -> "LogisticPD":
        if train["defaulted"].nunique() != 2:
            raise FitError("training data needs both outcomes")
        self.prep.fit(train)
        self.dropped = []
        self.dropped = _dependent(self._design(train))
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                result = sm.Logit(train["defaulted"].astype(float), self._design(train)).fit(
                    disp=0, maxiter=100
                )
            except Exception as error:  # statsmodels raises several unrelated types
                raise FitError(f"logistic fit failed: {error}") from error
        separated = any("Separation" in w.category.__name__ for w in caught)
        if separated or not result.mle_retvals["converged"]:
            raise FitError("logistic fit did not converge or the classes are separated")
        self.params = result.params
        self.train_pd = self.predict(train)
        return self

    def predict(self, X: pd.DataFrame) -> pd.Series:
        linear = self._design(X) @ self.params
        return pd.Series(1.0 / (1.0 + np.exp(-linear)), index=X.index, name="pd")

    def validate(self, test: pd.DataFrame) -> Scorecard:
        return validate_model(self, test)
