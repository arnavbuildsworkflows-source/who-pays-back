"""Public loan sample. Real rows are refused: see docs/data_terms.md."""
import pandas as pd
from riskcore.mc import stream

ALLOWED = ["pd", "bucket", "defaulted", "vintage"]
SIZE = 2000


def public_sample(rows: pd.DataFrame, *, synthetic: bool, seed: int = 20261215) -> list[dict]:
    if not synthetic:
        raise PermissionError("publishing real loan rows is not permitted (docs/data_terms.md)")
    if sorted(rows.columns) != sorted(ALLOWED):
        raise ValueError(f"sample rows may only hold {ALLOWED}")
    picked = stream(seed, "public-sample").choice(len(rows), min(SIZE, len(rows)), replace=False)
    chosen = rows.iloc[sorted(picked)][ALLOWED]
    return [
        {"pd": float(p), "bucket": int(b), "defaulted": int(d), "vintage": int(v)}
        for p, b, d, v in chosen.itertuples(index=False)
    ]
