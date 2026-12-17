# 06 – Non-functional requirements

| ID | Area | Requirement |
|---|---|---|
| N1 | Runtime | Python 3.14, managed with `uv`. Node.js (LTS) only to develop/build the frontend. |
| N2 | Launch | `uv run planner` starts the server on `127.0.0.1:8765` and opens the browser. Startup < 3 s on a normal laptop. |
| N3 | Locality | Binds to localhost by default; binding to another host prints a warning. No telemetry; the only outbound traffic is to the configured LLM provider. |
| N4 | Secrets | API keys never leave the server process except to their provider: never returned in full by the API, never logged, never written to project files. Settings file created with mode `600`. |
| N5 | Data safety | Every file write is atomic (write to temp file in the same folder, `fsync`, `os.replace`). Deleted projects go to `.trash/`. A corrupt index never blocks the app. A project file that fails to parse is listed as "unreadable" and left untouched. |
| N6 | Compatibility of data | Every JSON file carries `schema_version`; readers migrate older versions forward and refuse newer ones with a clear message. |
| N7 | Performance | Plans up to 200 nodes render and pan smoothly; any non-LLM API call answers in < 200 ms. |
| N8 | LLM context | The full project JSON plus 20 messages must fit comfortably in the model context (assumed ≤ 30k tokens for 200 nodes). LLM call timeout 120 s, shown with a cancellable "thinking" state. |
| N9 | Accessibility | WCAG 2.2 AA contrast; every action reachable by keyboard; effort and status never conveyed by color alone (label or icon always present); respects `prefers-reduced-motion` (zoom becomes instant). |
| N10 | i18n | All UI strings in `frontend/src/i18n/<lang>.json`; English and Italian at launch; missing keys fall back to English. Dates and relative times use `Intl`. |
| N11 | Browsers | Latest Chrome, Firefox and Safari on desktop. |
| N12 | Code quality | `ruff` (lint + format), `mypy --strict` on `src/`, TypeScript `strict`, ESLint. |
| N13 | Observability | Plain logging to stdout (INFO by default, `--log-level`); LLM requests logged without content or keys at INFO, with content at DEBUG. |
| N14 | Local hardening | Only localhost Host headers are accepted; state-changing API calls require the `X-Planner: 1` header, so other web pages cannot drive the API (ADR-0010). |
