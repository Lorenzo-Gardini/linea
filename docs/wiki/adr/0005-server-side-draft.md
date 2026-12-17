# ADR-0005 – One server-side draft per project

- **Status:** Accepted · 2026-12-17

## Context
All changes (LLM, manual edits, ticks) go to one draft that the user saves explicitly. Domain rules (validation, statuses,
progress, markers) must exist in one place only.

## Decision
The server keeps the draft in memory (`DraftStore` port, in-memory adapter). The frontend sends change sets and renders
the view the server returns. Save writes the draft; Discard reverts the plan but keeps chat messages.

## Alternatives
- Draft in the browser: survives server restarts, but would duplicate domain logic in TypeScript.
- Autosave of manual edits with a draft only for the LLM: two states to merge; rejected by the user.

## Consequences
A server restart loses unsaved drafts (the UI warns before leaving with unsaved changes). Every edit is one HTTP round trip
(local, < 200 ms).
