"""Gini decision tree written from scratch (challenger).

Ties go to the first column, then the lowest threshold.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from riskcore.models import RiskModel
from riskcore.report import Scorecard

from who_pays_back.evaluate import validate_model
from who_pays_back.preprocess import Preprocessor

MIN_GAIN = 1e-12


def gini_impurity(y) -> float:
    p = float(np.mean(y))
    return 2 * p * (1 - p)


def split_gain(y, left) -> float:
    y, left = np.asarray(y), np.asarray(left, dtype=bool)
    if left.all() or not left.any():
        return 0.0
    share = left.mean()
    children = share * gini_impurity(y[left]) + (1 - share) * gini_impurity(y[~left])
    return gini_impurity(y) - children


@dataclass
class Node:
    rate: float
    size: int
    column: str | None = None
    threshold: float = 0.0
    left: "Node | None" = None
    right: "Node | None" = None


def _best_split(x: np.ndarray, y: np.ndarray, min_leaf: int) -> tuple[float, float]:
    """(gain, threshold) over midpoints of one column, computed with running sums."""
    order = np.argsort(x, kind="stable")
    x, y = x[order], y[order]
    n = len(y)
    left_n = np.arange(1, n)
    valid = (x[:-1] < x[1:]) & (left_n >= min_leaf) & (n - left_n >= min_leaf)
    if not valid.any():
        return 0.0, 0.0
    left_sum = np.cumsum(y)[:-1]
    p_left, p_right = left_sum / left_n, (y.sum() - left_sum) / (n - left_n)
    children = 2 * (left_n * p_left * (1 - p_left) + (n - left_n) * p_right * (1 - p_right)) / n
    gains = np.where(valid, gini_impurity(y) - children, -np.inf)
    i = int(np.argmax(gains >= gains.max() - MIN_GAIN))
    return float(gains[i]), float((x[i] + x[i + 1]) / 2)


class TreePD(RiskModel):
    name = "tree"

    def __init__(self, numeric: list[str], categorical: list[str], max_depth: int, min_leaf: int):
        if max_depth < 0 or min_leaf < 1:
            raise ValueError("max_depth must be >= 0 and min_leaf >= 1")
        self.prep = Preprocessor(numeric, categorical)
        self.max_depth, self.min_leaf = max_depth, min_leaf

    def fit(self, train: pd.DataFrame) -> "TreePD":
        design = self.prep.fit(train).transform(train)
        y = train["defaulted"].to_numpy(dtype=float)
        self.root = self._grow(design.to_numpy(), y, list(design.columns), self.max_depth)
        self.train_pd = self.predict(train)
        return self

    def _grow(self, X, y, names: list[str], depth: int) -> Node:
        node = Node(float(y.mean()), len(y))
        if depth == 0:
            return node
        best_gain, best_j, best_t = MIN_GAIN, None, 0.0
        for j in range(X.shape[1]):
            gain, threshold = _best_split(X[:, j], y, self.min_leaf)
            if gain > best_gain + MIN_GAIN:
                best_gain, best_j, best_t = gain, j, threshold
        if best_j is not None:
            left = X[:, best_j] <= best_t
            node.column, node.threshold = names[best_j], best_t
            node.left = self._grow(X[left], y[left], names, depth - 1)
            node.right = self._grow(X[~left], y[~left], names, depth - 1)
        return node

    def predict(self, X: pd.DataFrame) -> pd.Series:
        design = self.prep.transform(X)
        out = pd.Series(0.0, index=X.index, name="pd")
        stack = [(self.root, np.arange(len(design)))]
        while stack:
            node, rows = stack.pop()
            if node.column is None:
                out.iloc[rows] = node.rate
                continue
            left = design[node.column].to_numpy()[rows] <= node.threshold
            stack += [(node.left, rows[left]), (node.right, rows[~left])]
        return out

    def leaf_sizes(self) -> list[int]:
        def walk(node: Node) -> list[int]:
            return [node.size] if node.column is None else walk(node.left) + walk(node.right)

        return walk(self.root)

    def validate(self, test: pd.DataFrame) -> Scorecard:
        return validate_model(self, test)
