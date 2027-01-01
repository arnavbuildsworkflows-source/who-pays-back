# Acquiring and preparing the dataset

Manual steps for the repository owner. No script registers, downloads or reads Freddie Mac data.
Read [data_terms.md](data_terms.md) first: publishing any real result, rows or
aggregates, is not cleared.

Items marked **unverified** could not be checked from anything held locally. Confirm
them against the user guide and file layout you receive.

## Checklist

1. [ ] Read the dataset terms and the general website terms in a browser. Decide whether
   your purpose fits the permitted use. Stop here if it does not.
2. [ ] Register and sign in to Clarity Data Intelligence, and accept the terms yourself.
3. [ ] Note the release name, the date you downloaded it and the last performance month
   it covers. That month is `cutoff`.
4. [ ] Download the user guide and the file layout for that release.
5. [ ] Download the annual sample for each vintage year the cohorts need. The configured
   study uses 2009, 2010, 2013 and 2017. Each sample is reported as 50,000 loans per
   full vintage year, pipe-delimited without header rows.
   - **Unverified:** file names (commonly `sample_orig_YYYY.txt` and
     `sample_svcg_YYYY.txt`), archive format, and whether samples can be downloaded per
     year.
   - Cohorts are chosen by first payment month, not vintage year. A year's first months
     can include loans from the previous vintage, and its last loans can fall into the
     next year (**unverified** for this release). Loans outside every range are unused.
6. [ ] Put the files in `data/raw/` (gitignored). Do not rename or edit them, and keep
   them out of `web`, `docs`, `public`, `static`, cloud-shared folders and chat tools.
7. [ ] `cp config/real.template.json data/raw/config.json` and fill it in:
   - `orig_path`, `perf_path`: a list with one entry per file, or a single path.
   - `orig_header`, `perf_header`: **every** column name in file order, from the layout.
     Names are your choice; the positions and the count must match.
   - `orig_map`, `perf_map`: for each field on the left, your header name.
   - `source`, `cutoff` (integer YYYYMM), and `cohorts`.
8. [ ] Confirm each mapped field means what [credit.md](credit.md) assumes. All of these
   are **unverified** against real files:

   | Field | Assumed |
   |---|---|
   | `first_payment`, `period` | YYYYMM; `period` is the reporting month |
   | `delinquency` | months past due as digits, or `RA`, or `XX` for unknown |
   | `zero_balance_code` | two digits or empty: 01 prepaid or matured; 02, 03, 09 default; 15, 16, 96 removed |
   | `credit_score`, `dti`, `ltv`, `cltv`, `mi_pct`, `units`, `borrowers` | numeric; missing codes 9999, 999 or 99 as in `features.py` |
   | `first_time_buyer`, `occupancy`, `purpose`, `channel`, `property_type` | text; missing code `9` or `99` |

9. [ ] Fix the cohorts before fitting anything. The template leaves them empty; the
   demo uses train `[200901, 201012]`, validation `[201301, 201312]`, test
   `[201701, 201712]`. Do not change them after seeing test results.
10. [ ] Run the preflight until it passes, then the pipeline.

## Commands

From the repository root (relative paths in the configuration resolve from there):

    uv sync --locked
    uv run --locked python pipelines/preflight.py --config data/raw/config.json
    uv run --locked python pipelines/run.py --config data/raw/config.json
    WHO_PAYS_BACK_RESULT=outputs/real/result.json uv run --locked streamlit run \
        app/streamlit_app.py --server.address localhost --browser.gatherUsageStats false

The preflight only reads. It prints file, column and count problems, never row values.
Before a real run starts, the pipeline moves the earlier `result.json`, `memo.pdf` and
`tune.json` in `outputs/real/` to `outputs/real/previous/<UTC time>/`, so a failed rerun
loses nothing and no old file looks current. Delete old folders yourself when you no
longer need them. A real run writes no scene file and no loan sample.

Keep the app bound to `localhost`: without it Streamlit can be reached from your
network.

## Resources

Measured with SYNTHETIC files shaped like the study (32 columns per file, about 51
performance rows per loan), whole pipeline including model fitting and memo:

| Loans | Performance rows | Performance file | Peak memory | Time |
|---|---|---|---|---|
| 20,000 | 1.0M | 86 MB (both files) | 0.5 GB | 5 s |
| 40,000 | 2.0M | 173 MB (both files) | 0.8 GB | 9 s |
| 100,000 | 5.1M | 432 MB (both files) | 1.6 GB | 19 s |
| 200,000 | 10.2M | 864 MB (both files) | 2.4 GB | 38 s |

Measured on an 8 GB Mac; peak is the larger of macOS peak footprint and resident size.
The preflight took 15 s and 0.2 GB at 200,000 loans.

For four annual samples plan for 8 GB of RAM with at least 4 GB free, and 5 GB of free
disk. Real histories may be longer and values differ, so treat these as estimates: from
the rows above, allow about 0.2 GB per extra million performance rows. Full (non-sample)
quarterly files are far larger and are not supported by this in-memory loader.

## Known limits

- One malformed row anywhere stops the run (see [credit.md](credit.md)).
- The private-folder guard refuses any path with a component named `web`, `docs`,
  `public` or `static`, so a checkout under macOS `~/Public` cannot run real data.
- The guard does not protect against copying files by hand.
