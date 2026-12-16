"""SYNTHETIC files in a provider-like shape: no header row, extra columns, several files."""
import pytest

from who_pays_back.run import (
    DEMO_COHORTS,
    ORIG_HEADER,
    PERF_HEADER,
    _execute,
    write_synthetic,
)
from who_pays_back.synthetic import CUTOFF

WIDE_ORIG = ["unused_a", *[f"p_{c}" for c in reversed(ORIG_HEADER)], "unused_b"]
WIDE_PERF = [*[f"p_{c}" for c in reversed(PERF_HEADER)], "unused_c", "unused_d"]


def vintage_files(folder, orig, perf):
    """One provider-shaped origination and performance file per vintage year."""
    paths = {"orig": [], "perf": []}
    for kind, source, lead, trail in (("orig", orig, ["z"], ["z"]), ("perf", perf, [], ["", "z"])):
        rows = [line.split("|") for line in source.read_text().splitlines()]
        for year in ("2009", "2010", "2013", "2017"):
            path = folder / f"{kind}_{year}.txt"
            path.write_text("".join("|".join(lead + r[::-1] + trail) + "\n"
                                    for r in rows if r[0][3:7] == year))
            paths[kind].append(str(path))
    return paths["orig"], paths["perf"]


def config(orig, perf):
    return {"orig_path": orig, "perf_path": perf, "orig_header": WIDE_ORIG,
            "perf_header": WIDE_PERF, "orig_map": {c: f"p_{c}" for c in ORIG_HEADER},
            "perf_map": {c: f"p_{c}" for c in PERF_HEADER}, "cutoff": CUTOFF,
            "cohorts": DEMO_COHORTS}


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    folder = tmp_path_factory.mktemp("in")
    orig, perf = write_synthetic(folder, per_year=1500)
    single = {"orig_path": str(orig), "perf_path": str(perf), "orig_header": ORIG_HEADER,
              "perf_header": PERF_HEADER, "orig_map": dict(zip(ORIG_HEADER, ORIG_HEADER)),
              "perf_map": dict(zip(PERF_HEADER, PERF_HEADER)), "cutoff": CUTOFF,
              "cohorts": DEMO_COHORTS}
    expected = _execute(single, folder / "out", synthetic=True)
    return vintage_files(folder, orig, perf), expected


def test_files_per_vintage_give_the_single_file_result(files, tmp_path):
    (orig, perf), expected = files
    result = _execute(config(orig, perf), tmp_path, synthetic=True)
    for key in ("models", "counts", "sample"):
        assert result[key] == expected[key], key
    assert [len(result["inputs"][k]) for k in ("orig", "perf")] == [4, 4]


def test_a_later_file_of_post_cutoff_rows_changes_no_history(files, tmp_path):
    (orig, perf), expected = files
    later = tmp_path / "perf_later.txt"
    later.write_text("0|9|202601|SYN2009000000||z\n" * 2)
    result = _execute(config(orig, [*perf, str(later)]), tmp_path, synthetic=True)
    assert result["models"] == expected["models"] and result["sample"] == expected["sample"]
    assert result["counts"]["load"]["rows_after_cutoff"] == 2


def test_the_same_file_listed_twice_is_refused(files, tmp_path):
    (orig, perf), _ = files
    with pytest.raises(ValueError, match="listed twice"):
        _execute(config(orig, [*perf, perf[0]]), tmp_path, synthetic=True)


@pytest.mark.parametrize("row", ["0|0|202601|SECRET", "0|0|202601|SECRET||z|extra", ""])
def test_a_malformed_row_after_the_cutoff_stops_and_is_located(files, tmp_path, row):
    (orig, perf), _ = files
    bad = tmp_path / "perf_bad.txt"
    bad.write_text(f"0|9|202601|SYN2009000000||z\n{row}\n")
    with pytest.raises(ValueError, match=r"perf_bad.txt line 2: \d fields") as error:
        _execute(config(orig, [*perf, str(bad)]), tmp_path, synthetic=True)
    assert "SECRET" not in str(error.value)


@pytest.mark.parametrize("column,value", [("p_first_payment", "2009-01"),
                                          ("p_first_payment", " 200901"),
                                          ("p_credit_score", "SECRET")])
def test_bad_values_stop_without_being_echoed(files, tmp_path, column, value):
    (orig, perf), _ = files
    with open(orig[0]) as handle:
        rows = handle.read().splitlines()
    cells = rows[0].split("|")
    cells[WIDE_ORIG.index(column)] = value
    bad = tmp_path / "orig_bad.txt"
    bad.write_text("\n".join(["|".join(cells), *rows[1:]]) + "\n")
    with pytest.raises(ValueError, match=column[2:]) as error:
        _execute(config([str(bad), *orig[1:]], perf), tmp_path, synthetic=True)
    assert value.strip() not in str(error.value)
