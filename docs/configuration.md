# Real-data run configuration

`data/raw/config.json` is gitignored. It has not been exercised on real Freddie Mac
files. Take `orig_header` and `perf_header` from the header file or file layout on the
dataset page, in file order; the files themselves have no header row.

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

`result.json` records under `inputs` the SHA-256 of both files and, as `config`, of the
headers, maps, cutoff and cohorts.

Set `cutoff` to the release's performance cutoff and fix the cohorts after inspecting
coverage and before fitting. Yearly sample files must be concatenated per type. The
tree grid's minimum leaf sizes assume development cohorts of several thousand loans.
