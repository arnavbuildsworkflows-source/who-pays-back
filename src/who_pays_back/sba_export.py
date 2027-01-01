"""Scene file for the website from one SBA study result. The source data is public domain."""
from datetime import date
from pathlib import Path

from riskcore.web import Meta, write_results

from who_pays_back.export import BUCKET_KEYS, SCHEMA, PublicationBlocked


def export_sba_scene(result: dict, out_path, commit: str) -> Path:
    if result.get("rights") != "US public domain":
        raise PermissionError("only public-domain results are exported for the site")
    champion, cohorts = result["models"]["logistic"], result["settings"]["cohorts"]
    empty = [str(row["b"]) for row in champion["buckets"] if not row["n"]]
    if empty:
        raise PublicationBlocked(f"champion bucket(s) {', '.join(empty)} empty; scene withheld")
    years = lambda start, end: f"{start // 100}-{end // 100}"
    payload = {
        "study": result["study"],
        "definition": result["definition"],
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
        "checks": result["checks"],
        "headline": result["headline"],
    }
    meta = Meta("scene2_credit/1.1", "who-pays-back", "unreleased", commit, date.today().isoformat(),
                result["source"], f"Real loans ({result['rights']}). {result['loss_basis']}")
    return write_results(meta, payload, SCHEMA, out_path)
