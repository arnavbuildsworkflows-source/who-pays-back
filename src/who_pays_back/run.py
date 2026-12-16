"""Wire the steps into one reproducible run. Everything downstream reads result.json."""
import hashlib
import json
import platform
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path

import pandas as pd
from riskcore.web import require_private

from who_pays_back.buckets import assign
from who_pays_back.evaluate import compare
from who_pays_back.features import CATEGORICAL, NUMERIC, features
from who_pays_back.labels import label
from who_pays_back.load import as_paths, load
from who_pays_back.logistic import LogisticPD
from who_pays_back.sample import public_sample
from who_pays_back.split import split
from who_pays_back.synthetic import CUTOFF, ORIG_HEADER, PERF_HEADER, write_synthetic
from who_pays_back.tree import TreePD
from who_pays_back.tune import GRID, tune

RESULT_SCHEMA = "credit_result/1"
DEMO_COHORTS = {"train": [200901, 201012], "validation": [201301, 201312],
                "test": [201701, 201712]}


def run_demo(out_dir, per_year: int = 4000) -> dict:
    out_dir = Path(out_dir)
    orig_path, perf_path = write_synthetic(out_dir / "inputs", per_year)
    config = {"orig_path": str(orig_path), "perf_path": str(perf_path),
              "orig_header": ORIG_HEADER, "perf_header": PERF_HEADER,
              "orig_map": dict(zip(ORIG_HEADER, ORIG_HEADER)),
              "perf_map": dict(zip(PERF_HEADER, PERF_HEADER)),
              "cutoff": CUTOFF, "cohorts": DEMO_COHORTS}
    return _execute(config, out_dir, synthetic=True)


def run(config_path, out_dir) -> dict:
    """Real run from a founder-written config; stops if an input is missing."""
    require_private(Path(out_dir) / "result.json")
    config = json.loads(Path(config_path).read_text())
    for key in ("orig_path", "perf_path"):
        for path in as_paths(config[key]):
            if not Path(path).is_file():
                raise FileNotFoundError(f"approved input not found: {path}")
    return _execute(config, Path(out_dir), synthetic=False)


def _prepare(config: dict):
    orig, perf, load_counts = load(
        config["orig_path"], config["perf_path"], config["orig_header"],
        config["perf_header"], config["orig_map"], config["perf_map"], config["cutoff"],
    )
    labels, excluded = label(orig, perf, config["cutoff"])
    table = features(orig).loc[labels["loan_id"]]
    if table["original_upb"].isna().any():
        raise ValueError("original balance is required for exposure")
    frame = labels.set_index("loan_id", drop=False).join(table)
    cohorts = {k: tuple(v) for k, v in config["cohorts"].items()}
    parts, dropped = split(frame.reset_index(drop=True), **cohorts)
    parts = {k: v.set_index("loan_id") for k, v in parts.items()}
    counts = {"loans": len(orig), "labelled": len(labels), "excluded": excluded,
              "load": load_counts, "label_not_yet_known": dropped,
              "cohorts": {k: _describe(v) for k, v in parts.items()}}
    return parts, counts


def _describe(part: pd.DataFrame) -> dict:
    return {"n": len(part), "defaults": int(part["defaulted"].sum()),
            "first_month": int(part["first_payment"].min()),
            "last_month": int(part["first_payment"].max()),
            "latest_label_available": int(part["label_available"].max()),
            "covid_window": int(part["covid_window"].sum())}


def _summary(out: dict) -> dict:
    card = out["scorecard"]
    keys = ("auc", "gini", "ks", "psi", "edges", "holm_p", "el")
    return {k: out[k] for k in keys} | {
        "buckets": [row | {"ci": row["ci"] and list(row["ci"])}
                    for row in out["buckets"].to_dict("records")],
        "rating": card.rating, "tests": [asdict(t) for t in card.tests],
    }


def _input_hashes(config: dict) -> dict:
    hashes = {k: [_sha256(p) for p in as_paths(config[f"{k}_path"])] for k in ("orig", "perf")}
    for kind, values in hashes.items():
        if len(set(values)) < len(values):
            raise ValueError(f"the same {kind} file content is listed twice")
    # A single path keeps the single-string form.
    return {k: v if isinstance(config[f"{k}_path"], list) else v[0] for k, v in hashes.items()}


def _execute(config: dict, out_dir: Path, synthetic: bool) -> dict:
    inputs = _input_hashes(config)
    parts, counts = _prepare(config)
    choice = tune(parts["train"], parts["validation"], NUMERIC, CATEGORICAL, GRID,
                  out_dir / "tune.json")
    development = pd.concat([parts["train"], parts["validation"]])
    test = parts["test"]
    models = {"logistic": LogisticPD(NUMERIC, CATEGORICAL),
              "tree": TreePD(NUMERIC, CATEGORICAL, **choice["chosen"])}
    predictions = {}
    for name, model in models.items():
        model.fit(development)
        predictions[name] = (model.train_pd, model.predict(test))
    # Both models share one preprocessing, fitted on development.
    counts["preprocessing"] = {
        cohort: models["logistic"].prep.issues(part)
        for cohort, part in (("development", development), ("test", test))
    }
    compared = compare(predictions, test["defaulted"], test["original_upb"])
    result = {
        "schema": RESULT_SCHEMA,
        "synthetic": synthetic,
        "source": "SYNTHETIC generator" if synthetic
        else config.get("source", "real data; source not stated in the run configuration"),
        "settings": {"cohorts": config["cohorts"], "cutoff": config["cutoff"],
                     "tree": choice["chosen"], "lgd_assumed": compared["logistic"]["el"]["lgd"],
                     "logistic_dropped_columns": models["logistic"].dropped},
        "inputs": inputs | {"config": _config_sha256(config)},
        "versions": {"python": platform.python_version()}
        | {p: version(p) for p in ("numpy", "pandas", "statsmodels", "diversification-fails")},
        "counts": counts,
        "models": {name: _summary(out) for name, out in compared.items()},
        "sample": None,
    }
    champion = compared["logistic"]
    if synthetic:
        scores = predictions["logistic"][1]
        rows = pd.DataFrame({
            "pd": scores, "bucket": assign(scores, champion["edges"]),
            "defaulted": test["defaulted"], "vintage": test["first_payment"] // 100,
        })
        result["sample"] = public_sample(rows, synthetic=True)
    failed = sum(champion["buckets"]["verdict"] == "fail")
    prefix = "SYNTHETIC data: " if synthetic else ""
    ranking = "AUC unavailable (test cohort has one outcome)" if champion["auc"] is None \
        else f"AUC {champion['auc']:.2f}"
    result["headline"] = (
        f"{prefix}the logistic model scores {ranking} on {len(test):,} later "
        f"loans and fails calibration in {failed} of 10 buckets."
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "result.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")
    return result


def _config_sha256(config: dict) -> str:
    """Hash of the mapping and cohort settings; file paths are left out."""
    keys = ("orig_header", "perf_header", "orig_map", "perf_map", "cutoff", "cohorts")
    text = json.dumps({k: config[k] for k in keys}, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()


def _sha256(path) -> str:
    with open(path, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()
