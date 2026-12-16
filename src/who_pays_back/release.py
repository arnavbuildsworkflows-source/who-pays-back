"""Gate before attaching release assets. python -m who_pays_back.release RESULT [--dry-run]"""
import sys
from pathlib import Path

from who_pays_back.app_data import is_synthetic, load_result

# Only the founder changes this, in a reviewed commit (docs/data_terms.md, position 2).
REAL_PUBLICATION_CLEARED = False


def check(result: dict, readme: str, *, dry_run: bool) -> None:
    if not is_synthetic(result) and not REAL_PUBLICATION_CLEARED:
        raise RuntimeError("publication of real results is not cleared (docs/data_terms.md)")
    if is_synthetic(result) and not dry_run:
        raise RuntimeError("synthetic results cannot be released as production")
    if result["headline"] not in readme:
        raise RuntimeError("README does not quote the headline of this run")


if __name__ == "__main__":
    readme = Path(__file__).resolve().parents[2] / "README.md"
    check(load_result(sys.argv[1]), readme.read_text(), dry_run="--dry-run" in sys.argv[2:])
    print("release check passed")
