"""SBA 7(a) loans (US public domain): one model recipe, tested in a calm period and in a crisis.

Everything that decides the result (cohorts, horizon, features) is fixed here, before scoring.
Definitions, and the leakage checks behind the excluded fields: docs/sba.md.
"""
import json
import platform
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from who_pays_back.buckets import assign, bucket_table
from who_pays_back.evaluate import compare
from who_pays_back.logistic import LogisticPD
from who_pays_back.run import RESULT_SCHEMA, _sha256, _summary
from who_pays_back.sample import public_sample
from who_pays_back.tree import TreePD
from who_pays_back.tune import GRID, tune

FILES = ("FOIA_7a_FY2000_FY2009_asof_260930.csv", "FOIA_7a_FY2010_FY2019_asof_260930.csv")
COLUMNS = ["GrossApproval", "SBAGuaranteedApproval", "ApprovalDate", "ProcessingMethod", "TermInMonths",
           "NaicsCode", "FranchiseCode", "BusinessType", "BusinessAge", "LoanStatus", "ChargeOffDate",
           "GrossChargeOffAmount"]
NEVER_FUNDED = {"CANCLD", "COMMIT"}
HORIZON_MONTHS, LAG_MONTHS = 36, 3
DEFINITION = (f"Default: the loan was charged off within {HORIZON_MONTHS} months of approval. "
              "Charge-off comes after missed payments, so this is later than 90 days past due.")
NUMERIC = ["log10_amount", "guarantee_share", "new_business", "franchise"]
CATEGORICAL = ["program", "business_type", "sector"]
PROGRAMS = {"Preferred Lenders Program", "SBA Express Program", "7a General", "Low Documentation Program",
            "Certified Lenders Program", "Community Express", "Patriot Express Loans"}
NEW = {"New, Less than 1 Year old", "Startup, Loan Funds will Open Business"}
SECTORS = {"31": "manufacturing", "32": "manufacturing", "33": "manufacturing", "44": "retail", "45": "retail",
           "48": "transport", "49": "transport", "23": "construction", "42": "wholesale", "54": "professional",
           "56": "admin", "62": "health", "71": "recreation", "72": "food_lodging", "81": "other_services"}


@dataclass(frozen=True)
class Study:
    name: str
    train: tuple[str, str]
    validation: tuple[str, str]
    test: tuple[str, str]


# The calm test horizon ends before March 2020; the crisis test horizon spans 2008-09.
STUDIES = {
    "calm": Study("calm", ("2010-01", "2011-12"), ("2012-01", "2012-12"), ("2016-04", "2016-12")),
    "crisis": Study("crisis", ("2001-01", "2002-06"), ("2002-07", "2002-12"), ("2006-04", "2007-12")),
}


def read_loans(folder: Path, files=FILES) -> pd.DataFrame:
    """Funded loans with typed columns. The files carry no loan number, so rows are numbered."""
    parts = []
    for name in files:
        raw = pd.read_csv(folder / name, usecols=COLUMNS, dtype=str)
        raw.index = [f"{name[8:14]}-{i}" for i in range(len(raw))]
        parts.append(raw[~raw.LoanStatus.isin(NEVER_FUNDED)])
    loans = pd.concat(parts)
    for column in ("ApprovalDate", "ChargeOffDate"):
        loans[column] = pd.to_datetime(loans[column], format="%Y-%m-%d")
    for column in ("GrossApproval", "SBAGuaranteedApproval", "TermInMonths", "GrossChargeOffAmount"):
        loans[column] = pd.to_numeric(loans[column])
    if loans.ApprovalDate.isna().any() or not (loans.GrossApproval > 0).all():
        raise ValueError("every loan needs an approval date and a positive amount")
    return loans


def prepare(loans: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Outcome and approval-time features. A charge-off without a date cannot be labelled."""
    undated = (loans.LoanStatus == "CHGOFF") & loans.ChargeOffDate.isna()
    d = loans[~undated]
    deadline = d.ApprovalDate + pd.DateOffset(months=HORIZON_MONTHS)
    out = pd.DataFrame({
        "approved": d.ApprovalDate,
        "defaulted": (d.ChargeOffDate <= deadline).astype(int),
        "amount": d.GrossApproval, "charged_off": d.GrossChargeOffAmount,
        "log10_amount": np.log10(d.GrossApproval),
        "guarantee_share": d.SBAGuaranteedApproval / d.GrossApproval,
        "new_business": d.BusinessAge.isin(NEW).astype(float),
        "franchise": d.FranchiseCode.notna().astype(float),
        "program": d.ProcessingMethod.where(d.ProcessingMethod.isin(PROGRAMS), "other"),
        "business_type": d.BusinessType,
        "sector": d.NaicsCode.str[:2].map(SECTORS).fillna("other"),
        # kept only for the leakage demonstration, never a model feature
        "odd_term": (d.TermInMonths % 12 != 0).astype(float),
    })
    return out, int(undated.sum())


def cohorts(frame: pd.DataFrame, study: Study) -> dict[str, pd.DataFrame]:
    """Three approval windows, each fully labelled before the next one starts."""
    windows = {k: getattr(study, k) for k in ("train", "validation", "test")}
    bounds = {k: (pd.Timestamp(a), pd.Timestamp(b) + pd.offsets.MonthEnd()) for k, (a, b) in windows.items()}
    known = pd.DateOffset(months=HORIZON_MONTHS + LAG_MONTHS)
    if bounds["train"][1] >= bounds["validation"][0] or bounds["validation"][1] + known > bounds["test"][0]:
        raise ValueError("development outcomes must be known before the test window opens")
    return {k: frame[frame.approved.between(*b)] for k, b in bounds.items()}


def severity(development: pd.DataFrame) -> float:
    """Charged-off balance over approved amount for development defaults, before later recoveries."""
    bad = development[development.defaulted == 1]
    return float(np.minimum(bad.charged_off, bad.amount).sum() / bad.amount.sum())


def shift_to_rate(scores: pd.Series, rate: float) -> pd.Series:
    """Move every log-odds by one constant so that the mean PD equals `rate`. Ranking is unchanged."""
    odds = np.log(scores / (1 - scores))
    mean = lambda c: float((1 / (1 + np.exp(-(odds + c)))).mean()) - rate
    return 1 / (1 + np.exp(-(odds + brentq(mean, -20, 20))))


def evaluate_study(frame: pd.DataFrame, study: Study, out: Path, grid=GRID) -> dict:
    parts = cohorts(frame, study)
    choice = tune(parts["train"], parts["validation"], NUMERIC, CATEGORICAL, grid, out / "tune.json")
    development, test = pd.concat([parts["train"], parts["validation"]]), parts["test"]
    models = {"logistic": LogisticPD(NUMERIC, CATEGORICAL),
              "tree": TreePD(NUMERIC, CATEGORICAL, **choice["chosen"])}
    scores = {}
    for name, model in models.items():
        model.fit(development)
        scores[name] = (model.train_pd, model.predict(test))
    lgd = severity(development)
    compared = compare(scores, test.defaulted, test.amount, lgd)
    champion, predicted = compared["logistic"], scores["logistic"][1]

    actual = float(test.defaulted.mean())
    shifted = bucket_table(champion["edges"], shift_to_rate(predicted, actual), test.defaulted, grouped_by=predicted)
    leaky = LogisticPD([*NUMERIC, "odd_term"], CATEGORICAL).fit(development)
    leaky_auc = compare({"leaky": (leaky.train_pd, leaky.predict(test))}, test.defaulted, test.amount)["leaky"]["auc"]
    bad = test[test.defaulted == 1]
    whole = lambda window: [int(x.replace("-", "")) for x in window]
    failed = sum(champion["buckets"].verdict == "fail")
    return {
        "schema": RESULT_SCHEMA, "synthetic": False, "rights": "US public domain", "study": study.name,
        "source": "US Small Business Administration, 7(a) FOIA loan files as of 2026-09-30",
        "definition": DEFINITION,
        "loss_basis": f"Expected loss is {HORIZON_MONTHS}-month PD x {lgd:.0%} severity (charged-off share of "
                      "development defaults, before recoveries) x approved amount (USD).",
        "settings": {"cohorts": {k: whole(getattr(study, k)) for k in ("train", "validation", "test")},
                     "cutoff": 202609, "tree": choice["chosen"], "lgd_assumed": lgd,
                     "logistic_dropped_columns": models["logistic"].dropped},
        "versions": {"python": platform.python_version()}
        | {p: version(p) for p in ("numpy", "pandas", "statsmodels", "diversification-fails")},
        "counts": {"cohorts": {k: {"n": len(v), "defaults": int(v.defaulted.sum()), "rate": float(v.defaulted.mean())}
                               for k, v in parts.items()},
                   "preprocessing": {"test": models["logistic"].prep.issues(test)}},
        "models": {name: _summary(x) for name, x in compared.items()},
        "checks": {
            "predicted_rate": float(predicted.mean()), "actual_rate": actual,
            "actual_over_predicted": actual / float(predicted.mean()),
            "realised_loss": float(np.minimum(bad.charged_off, bad.amount).sum()),
            "hindsight_shift": {"failed_buckets": int((shifted.verdict == "fail").sum()),
                                "worst_gap": float((shifted.default_rate - shifted.pd_mean).dropna().abs().max()),
                                "buckets": [{"b": int(r.b), "n": int(r.n), "pd_mean": float(r.pd_mean), "verdict": r.verdict}
                                            for r in shifted.itertuples()]},
            "leakage": {"field": "loan term not a whole number of years", "auc_without": champion["auc"],
                        "auc_with": leaky_auc},
        },
        "coefficients": models["logistic"].params.drop("const").sort_values(key=abs, ascending=False).round(4).to_dict(),
        "sample": public_sample(pd.DataFrame({
            "pd": predicted, "bucket": assign(predicted, champion["edges"]), "defaulted": test.defaulted,
            "vintage": test.approved.dt.year}), synthetic=False, public_domain=True),
        "headline": f"On {len(test):,} SBA loans approved {study.test[0]} to {study.test[1]}, the logistic model "
                    f"ranks with AUC {champion['auc']:.2f}, predicts {predicted.mean():.1%} defaults against "
                    f"{actual:.1%} observed, and fails calibration in {failed} of 10 buckets.",
    }


def run_studies(folder: Path, out: Path) -> dict[str, dict]:
    loans = read_loans(folder)
    frame, undated = prepare(loans)
    inputs = {name: _sha256(folder / name) for name in FILES}
    jobs = []
    for study in STUDIES.values():  # each study only needs its own approval years
        used = frame[frame.approved.between(study.train[0], pd.Timestamp(study.test[1]) + pd.offsets.MonthEnd())]
        jobs.append((used, study, out / study.name, inputs, undated))
    del loans, frame
    with ProcessPoolExecutor(max_workers=2) as pool:
        return {result["study"]: result for result in pool.map(_one, jobs)}


def _one(job) -> dict:
    frame, study, target, inputs, undated = job
    target.mkdir(parents=True, exist_ok=True)
    result = evaluate_study(frame, study, target) | {"inputs": inputs}
    result["counts"]["charge_offs_without_date"] = undated
    (target / "result.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")
    return result
