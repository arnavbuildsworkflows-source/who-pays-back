# Real-data run configuration

`data/raw/config.json` is gitignored. Start from `config/real.template.json` and follow
[acquisition.md](acquisition.md). It has not been exercised on real Freddie Mac files.
The files have no header row, so headers list every column in file order. A path may be
one string or a list of files (for example one per vintage), read in order as one table;
listing the same content twice is refused.

```json
{
  "orig_path": "data/raw/sample_orig.txt",
  "perf_path": "data/raw/sample_perf.txt",
  "orig_header": ["every column name, in order"],
  "perf_header": ["every column name, in order"],
  "orig_map": {"loan_id": "...", "first_payment": "...", "credit_score": "...",
               "dti": "...", "ltv": "...", "cltv": "...", "mi_pct": "...",
               "interest_rate": "...", "original_upb": "...", "units": "...",
               "borrowers": "...", "first_time_buyer": "...", "occupancy": "...",
               "purpose": "...", "channel": "...", "property_type": "..."},
  "perf_map": {"loan_id": "...", "period": "...", "delinquency": "...",
               "zero_balance_code": "..."},
  "source": "dataset name, release and file names",
  "cutoff": 202509,
  "cohorts": {"train": [200901, 201012], "validation": [201301, 201312],
              "test": [201701, 201712]}
}
```

`result.json` records under `inputs` the SHA-256 of each file (a list when the path is
a list) and, as `config`, of the headers, maps, cutoff and cohorts.

Set `cutoff` to the release's performance cutoff and fix the cohorts after inspecting
coverage and before fitting. The tree grid's minimum leaf sizes assume development
cohorts of several thousand loans. Memory and time are in
[acquisition.md](acquisition.md#resources).
