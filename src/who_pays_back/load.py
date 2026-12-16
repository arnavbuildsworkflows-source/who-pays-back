"""Read pipe-delimited origination and performance files with no header row."""
import csv

import pandas as pd


def _read(path, header: list[str], mapping: dict[str, str]) -> pd.DataFrame:
    with open(path, newline="") as handle:
        rows = list(csv.reader(handle, delimiter="|", quoting=csv.QUOTE_NONE))
    if any(len(row) != len(header) for row in rows):
        raise ValueError("row width does not match the file layout")
    raw = pd.DataFrame(rows, columns=header, dtype=str)
    return raw[list(mapping.values())].set_axis(list(mapping), axis=1)


def _months(column: pd.Series) -> pd.Series:
    if not column.str.fullmatch(r"(19|20)\d\d(0[1-9]|1[0-2])").all():
        raise ValueError(f"{column.name} must be YYYYMM")
    return column.astype(int)


def load(orig_path, perf_path, orig_header, perf_header, orig_map, perf_map):
    """Return (origination, performance, counts). Loans with duplicate keys are dropped."""
    orig = _read(orig_path, orig_header, orig_map)
    perf = _read(perf_path, perf_header, perf_map)
    if (orig["loan_id"] == "").any() or (perf["loan_id"] == "").any():
        raise ValueError("empty loan identifier")
    orig["first_payment"] = _months(orig["first_payment"])
    perf["period"] = _months(perf["period"])
    bad_orig = set(orig.loc[orig["loan_id"].duplicated(), "loan_id"])
    bad_month = set(perf.loc[perf.duplicated(["loan_id", "period"]), "loan_id"])
    orphan = ~perf["loan_id"].isin(orig["loan_id"])
    counts = {
        "duplicate_month_loans": len(bad_month),
        "duplicate_origination_loans": len(bad_orig),
        "orphan_rows": int(orphan.sum()),
    }
    orig = orig[~orig["loan_id"].isin(bad_orig | bad_month)].reset_index(drop=True)
    perf = perf[perf["loan_id"].isin(orig["loan_id"])].reset_index(drop=True)
    return orig, perf, counts
