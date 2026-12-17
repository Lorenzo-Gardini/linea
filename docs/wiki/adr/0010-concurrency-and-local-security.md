# ADR-0010 – Single event loop and local-only hardening

- **Status:** Accepted · 2026-12-17

## Context
Two browser tabs can call the API at the same time; a save is check-revision-then-write and must not interleave with
another save. The server listens on localhost, but any web page the user visits can send requests to
`http://127.0.0.1:8765` (cross-site requests) or reach it through a hostname that resolves to 127.0.0.1 (DNS rebinding).
Such a page could change settings (e.g. point the LLM base URL to a server it controls) or delete projects.

## Decision
- Every route is `async def` and calls the (fast, local) services directly, so all requests run one at a time in the
  single event loop: no request runs in a worker thread, and saves are serialized without locks. A test asserts that
  every route is a coroutine function. Long waits (the LLM call in phase 4) must `await` and re-read the draft afterwards.
- `TrustedHostMiddleware` accepts only `127.0.0.1`, `localhost`, `::1` (plus the `--host` value when it is a concrete
  address): blocks DNS rebinding.
- Every `/api` request other than GET/HEAD must carry `X-Planner: 1`. A custom header makes the browser send a CORS
  preflight, which the server never approves, so pages from other origins cannot make state-changing calls.

## Alternatives
- Thread pool (sync routes) plus a lock per project: more moving parts for a single-user app.
- CSRF tokens: need a token endpoint and storage; the custom header gives the same protection here.

## Consequences
File I/O blocks the loop for a few milliseconds per request (acceptable locally, N7). GET endpoints stay readable by
any local process, which is fine: they never return keys.
