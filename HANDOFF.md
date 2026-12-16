# Handoff

Status on 2026-12-15: ready for a local real-data run once the founder has the data.
All results so far are SYNTHETIC; nothing has been validated on real loans.

Phase 4 done: multi-file ingestion, read-only preflight, configuration template,
private-output guard, malformed-row policy, full-pipeline memory measurement,
[docs/acquisition.md](docs/acquisition.md). Peer review of the Phase 4 changes: pending.

Blocked on the founder: registration and terms review, download, field mapping check,
publication rights, repository licence, remote and pinned riskcore (CI has never run),
release. File names and layout are unverified.

Check: `uv run --locked pytest -q` (131 passed) and `uvx ruff@0.17.7 check .`.

Commit rule: no automated attribution lines. No automated requests to Freddie Mac sites.
