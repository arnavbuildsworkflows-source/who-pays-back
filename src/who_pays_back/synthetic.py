"""SYNTHETIC loans for tests and the demo. Not evidence about any real mortgage."""
from pathlib import Path

import numpy as np
from riskcore.mc import stream

from who_pays_back.features import CATEGORICAL, NUMERIC
from who_pays_back.labels import add_months

ORIG_HEADER = ["loan_id", "first_payment", *NUMERIC, *CATEGORICAL]
PERF_HEADER = ["loan_id", "period", "delinquency", "zero_balance_code"]
CUTOFF = 202509
YEARS = (2009, 2010, 2013, 2017)


def write_synthetic(folder: Path, per_year: int = 4000, seed: int = 20261215) -> tuple[Path, Path]:
    rng = stream(seed, "synthetic-loans")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    origs, perfs = [], []
    for year in YEARS:
        for i in range(per_year):
            loan, first = f"SYN{year}{i:06d}", year * 100 + int(rng.integers(1, 13))
            score = int(np.clip(rng.normal(740, 50), 300, 850))
            ltv, dti = int(rng.integers(30, 98)), int(rng.integers(10, 50))
            values = {"credit_score": score, "dti": dti, "ltv": ltv, "cltv": ltv, "mi_pct": 0,
                      "interest_rate": round(float(rng.uniform(3, 7)), 3),
                      "original_upb": 1000 * int(rng.integers(50, 600)), "units": 1,
                      "borrowers": int(rng.integers(1, 3)), "first_time_buyer": "N",
                      "occupancy": str(rng.choice(["P", "S", "I"])),
                      "purpose": str(rng.choice(["P", "C", "N"])), "channel": "R",
                      "property_type": "SF"}
            origs.append([loan, first, *[values[c] for c in NUMERIC + CATEGORICAL]])
            logit = -3.2 - 0.018 * (score - 740) + 0.025 * (ltv - 70) + 0.04 * (dti - 30)
            bad = rng.uniform() < 1 / (1 + np.exp(-logit))
            prepaid = not bad and rng.uniform() < 0.15
            event = int(rng.integers(4, 25))
            for m in range(1, (event if bad or prepaid else 24) + 1):
                hit = m == event
                perfs.append([loan, add_months(first, m - 1), "3" if bad and hit else "0",
                              "01" if prepaid and hit else ""])
    paths = folder / "orig.txt", folder / "perf.txt"
    for path, rows in zip(paths, (origs, perfs)):
        path.write_text("".join("|".join(map(str, r)) + "\n" for r in rows))
    return paths
