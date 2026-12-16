"""Read-only check of a real-run setup. Messages hold names and counts, never row values."""
import csv
import json
import re
from collections import Counter
from pathlib import Path

from riskcore.web import require_private

from who_pays_back.features import CATEGORICAL, NUMERIC, is_number
from who_pays_back.labels import DEFAULT_CODES, REMOVED_CODES
from who_pays_back.load import as_paths
from who_pays_back.run import _sha256

FIELDS = {"orig": ["loan_id", "first_payment", *NUMERIC, *CATEGORICAL],
          "perf": ["loan_id", "period", "delinquency", "zero_balance_code"]}
KEYS = ["orig_path", "perf_path", "orig_header", "perf_header", "orig_map", "perf_map",
        "cutoff", "cohorts"]
MONTH = re.compile(r"(19|20)\d\d(0[1-9]|1[0-2])")
ZERO_CODES = {"", "01"} | DEFAULT_CODES | REMOVED_CODES


def _is_month(value) -> bool:
    return isinstance(value, int) and MONTH.fullmatch(str(value)) is not None


RULES = {
    "loan_id": (bool, "{n} empty loan identifier(s)"),
    "first_payment": (MONTH.fullmatch, "{n} first_payment value(s) not YYYYMM"),
    "period": (MONTH.fullmatch, "{n} period value(s) not YYYYMM"),
    "delinquency": (lambda v: v.isdigit() or v in ("RA", "XX"),
                    "{n} unrecognised delinquency status(es), see docs/credit.md"),
    "zero_balance_code": (ZERO_CODES.__contains__,
                          "{n} unrecognised zero_balance_code(s), codes must be two digits"),
} | {name: (is_number, "{n} non-numeric " + name + " value(s)") for name in NUMERIC}


def _columns(config: dict, kind: str, problems: list) -> dict | None:
    """Positions of the mapped fields, or None if the layout is not usable."""
    header, mapping = config.get(f"{kind}_header"), config.get(f"{kind}_map")
    if not isinstance(header, list) or not isinstance(mapping, dict):
        return None
    before = len(problems)
    repeated = sorted(name for name, n in Counter(header).items() if n > 1)
    if repeated:
        problems.append(f"{kind}_header repeats {', '.join(repeated)}")
    for field in FIELDS[kind]:
        if field not in mapping:
            problems.append(f"{kind}_map lacks {field}")
        elif mapping[field] not in header:
            problems.append(f"{kind}_map.{field}: '{mapping[field]}' is not in {kind}_header")
    if len(problems) > before:
        return None
    return {field: header.index(mapping[field]) for field in FIELDS[kind]}


def _scan(path: Path, width: int, columns: dict, cohorts: dict, problems: list) -> Counter:
    """Stream one file; return the number of rows that fall in each cohort."""
    bad, wrong, first_wrong, found = Counter(), 0, 0, Counter()
    try:
        with open(path, newline="", encoding="utf-8") as handle:
            reader = csv.reader(handle, delimiter="|", quoting=csv.QUOTE_NONE)
            for row in reader:
                if len(row) != width:
                    wrong, first_wrong = wrong + 1, first_wrong or reader.line_num
                    continue
                for field, position in columns.items():
                    if field in RULES and not RULES[field][0](row[position]):
                        bad[field] += 1
                if "first_payment" in columns:
                    month = row[columns["first_payment"]]
                    for name, span in cohorts.items():
                        if month.isdigit() and span[0] <= int(month) <= span[1]:
                            found[name] += 1
    except (UnicodeDecodeError, csv.Error):
        problems.append(f"{path.name}: not readable as pipe-delimited UTF-8 text")
    if wrong:
        problems.append(f"{path.name}: {wrong} row(s) with the wrong number of fields, "
                        f"first at line {first_wrong}")
    problems += [f"{path.name}: {RULES[field][1].format(n=n)}" for field, n in bad.items()]
    return found


def _periods(config: dict, problems: list) -> dict:
    """Check cutoff and cohorts; return the cohort ranges that are usable."""
    if not _is_month(config.get("cutoff")):
        problems.append("cutoff must be an integer YYYYMM (last covered performance month)")
    given = config.get("cohorts") if isinstance(config.get("cohorts"), dict) else {}
    cohorts = {}
    for name in ("train", "validation", "test"):
        span = given.get(name)
        if isinstance(span, list) and len(span) == 2 and all(map(_is_month, span)):
            cohorts[name] = span
        else:
            problems.append(f"cohorts.{name} must be [first YYYYMM, last YYYYMM]")
    ordered = [month for span in cohorts.values() for month in span]
    if len(cohorts) == 3 and not (ordered[0] <= ordered[1] < ordered[2] <= ordered[3]
                                  < ordered[4] <= ordered[5]):
        problems.append("cohort ranges must be ordered and disjoint")
    return cohorts


def preflight(config_path) -> list[str]:
    """Return every problem found; an empty list means a run can be attempted."""
    try:
        config = json.loads(Path(config_path).read_text())
        if not isinstance(config, dict):
            raise TypeError("not a JSON object")
    except (OSError, TypeError, ValueError) as error:
        return [f"configuration cannot be read: {error}"]
    problems = [f"configuration lacks {key}" for key in KEYS if key not in config]
    if "REPLACE" in json.dumps(config):
        problems.append("configuration still holds REPLACE placeholders from the template")
    cohorts = _periods(config, problems)
    for kind in ("orig", "perf"):
        columns = _columns(config, kind, problems)
        hashes, found = [], Counter()
        paths = []
        if f"{kind}_path" in config:
            try:
                paths = as_paths(config[f"{kind}_path"])
            except ValueError:
                problems.append(f"{kind}_path must be a file path or a non-empty list of them")
        for path in map(Path, paths):
            if not path.is_file():
                problems.append(f"{kind} file not found: {path}")
                continue
            try:
                require_private(path)
            except ValueError:
                problems.append(f"{path.name} is in a public folder (web, docs, public, static)")
            hashes.append(_sha256(path))
            if columns:
                found += _scan(path, len(config[f"{kind}_header"]), columns, cohorts, problems)
        if len(set(hashes)) < len(hashes):
            problems.append(f"the same {kind} file content is listed twice")
        if kind == "orig" and columns and hashes:
            problems += [f"no loans in the {name} cohort" for name in cohorts if not found[name]]
    return problems
