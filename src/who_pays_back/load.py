"""Read pipe-delimited origination and performance files with no header row."""
import csv
import os
import sys
from pathlib import Path

import pandas as pd

from who_pays_back.labels import HORIZON


def as_paths(value) -> list:
    """A configured input is one path or a list of paths, for example one per vintage."""
    paths = [value] if isinstance(value, (str, os.PathLike)) else value
    if not (isinstance(paths, list) and paths
            and all(isinstance(p, (str, os.PathLike)) for p in paths)):
        raise ValueError("an input path must be a file path or a non-empty list of them")
    return paths


def _read(paths, header: list[str], mapping: dict[str, str]) -> pd.DataFrame:
    """Keep only mapped columns. Any row of the wrong width stops the run: its fields
    cannot be located, so it cannot be shown to be later than the cutoff."""
    columns = [header.index(name) for name in mapping.values()]
    rows = []
    for path in as_paths(paths):
        with open(path, newline="") as handle:
            reader = csv.reader(handle, delimiter="|", quoting=csv.QUOTE_NONE)
            for row in reader:
                if len(row) != len(header):
                    raise ValueError(f"{Path(path).name} line {reader.line_num}: {len(row)} "
                                     f"fields, the file layout has {len(header)}")
                rows.append(tuple(sys.intern(row[i]) for i in columns))
    return pd.DataFrame(rows, columns=list(mapping), dtype=str)


def _months(column: pd.Series) -> pd.Series:
    if not column.str.fullmatch(r"(19|20)\d\d(0[1-9]|1[0-2])").all():
        raise ValueError(f"{column.name} must be YYYYMM")
    return column.astype(int)


def _serial(month: pd.Series) -> pd.Series:
    return month // 100 * 12 + month % 100


def load(orig_path, perf_path, orig_header, perf_header, orig_map, perf_map, cutoff=None):
    """Return (origination, performance, counts). Loans with duplicate keys are dropped.

    Only rows in months 1 to 24 of their loan, and not after `cutoff` (the last
    covered performance month), are read, so later rows cannot change history.
    """
    orig = _read(orig_path, orig_header, orig_map)
    perf = _read(perf_path, perf_header, perf_map)
    if (orig["loan_id"] == "").any() or (perf["loan_id"] == "").any():
        raise ValueError("empty loan identifier")
    orig["first_payment"] = _months(orig["first_payment"])
    perf["period"] = _months(perf["period"])
    # A row dated after the cutoff does not duplicate a loan already known by then.
    future = orig["first_payment"] > cutoff if cutoff else orig["first_payment"] < 0
    repeat = future & orig["loan_id"].isin(orig.loc[~future, "loan_id"])
    orig = orig[~repeat]
    bad_orig = set(orig.loc[orig["loan_id"].duplicated(), "loan_id"])
    first = orig[~orig["loan_id"].isin(bad_orig)].set_index("loan_id")["first_payment"]
    start = perf["loan_id"].map(first)
    offset = _serial(perf["period"]) - _serial(start)
    late = start.notna() & (perf["period"] > cutoff if cutoff else False)
    outside = ~late & ((offset < 0) | (offset >= HORIZON))
    eligible = perf[~late & ~outside]
    bad_month = set(eligible.loc[eligible.duplicated(["loan_id", "period"]), "loan_id"])
    aside = perf[late | outside]
    bad_aside = set(aside.loc[aside.duplicated(["loan_id", "period"]), "loan_id"])
    orphan = ~perf["loan_id"].isin(orig["loan_id"])
    counts = {
        "duplicate_month_loans": len(bad_month),
        "duplicate_origination_loans": len(bad_orig),
        "orphan_rows": int(orphan.sum()),
    }
    if cutoff:
        counts |= {"origination_rows_after_cutoff": int(repeat.sum()),
                   "rows_after_cutoff": int(late.sum()),
                   "rows_outside_horizon": int(outside.sum()),
                   "duplicate_month_loans_outside_window": len(bad_aside)}
    orig = orig[~orig["loan_id"].isin(bad_orig | bad_month)].reset_index(drop=True)
    perf = eligible[eligible["loan_id"].isin(orig["loan_id"])].reset_index(drop=True)
    return orig, perf, counts
