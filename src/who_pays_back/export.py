"""Turn an internal result into scene2_credit.json through the shared writer."""
from datetime import date
from pathlib import Path

from riskcore.web import Meta, write_results

from who_pays_back.app_data import is_synthetic
from who_pays_back.loss import basis

SCHEMA = Path(__file__).resolve().parents[2] / "web" / "scene2_credit.schema.json"
BUCKET_KEYS = ("b", "n", "pd_mean", "default_rate", "ci", "binom_p", "verdict")


class PublicationBlocked(ValueError):
    pass


def export_scene(result: dict, out_path, commit: str) -> Path:
    if not is_synthetic(result):
        raise PermissionError("real-data publication is not permitted (docs/data_terms.md)")
    Path(out_path).unlink(missing_ok=True)  # a refusal must not leave an older scene
    champion, cohorts = result["models"]["logistic"], result["settings"]["cohorts"]
    if any(m["auc"] is None or m["ks"] is None for m in result["models"].values()):
        raise PublicationBlocked("test cohort has one outcome, AUC and KS unavailable; "
                                 "scene withheld")
    empty = [str(row["b"]) for row in champion["buckets"] if not row["n"]]
    if empty:
        raise PublicationBlocked(f"champion bucket(s) {', '.join(empty)} empty; scene withheld")
    years = lambda start, end: f"{start // 100}-{end // 100}"
    payload = {
        "loans": result["sample"],
        "buckets": [{k: row[k] for k in BUCKET_KEYS} for row in champion["buckets"]],
        "metrics": {
            "auc": champion["auc"], "ks": champion["ks"], "psi": champion["psi"],
            "challenger_auc": result["models"]["tree"]["auc"],
            "train_period": years(cohorts["train"][0], cohorts["validation"][1]),
            "test_period": years(*cohorts["test"]),
        },
        "el": {"total": champion["el"]["total"],
               "by_bucket": [{"b": i, "el": v} for i, v in enumerate(champion["el"]["by_bucket"], 1)]},
        "headline": result["headline"],
    }
    meta = Meta("scene2_credit/1.0", "who-pays-back", "demo", commit, date.today().isoformat(),
                "SYNTHETIC generator in who_pays_back.synthetic",
                "SYNTHETIC sample data; not evidence about real mortgages. "
                + basis(result["settings"]["lgd_assumed"]))
    return write_results(meta, payload, SCHEMA, out_path)
