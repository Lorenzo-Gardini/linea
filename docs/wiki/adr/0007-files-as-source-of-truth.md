# ADR-0007 – Project files are the source of truth; the index is a cache

- **Status:** Accepted · 2026-12-17

## Decision
One JSON file per project holds everything (plan, context, chat). `index.json` only caches summaries and is rebuilt whenever
missing, corrupt or stale. Changing the projects folder only re-points the app; it never moves files. Deletion moves files to `.trash/`.

## Consequences
A broken index can never lose data; folders synced from another machine just work. Listing many projects requires the
index to be fresh (cheap check on `(id, revision)` pairs).
