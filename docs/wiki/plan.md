# Plan

Mostly waterfall up to a working prototype (end of phase 5), then iterative: requirement changes update the wiki first,
then the code. Tick a task only when it meets the [Definition of Done](07-definition-of-done.md).
Detailed implementation plans for each phase go in `docs/plans/` and link back here.

## Phase 0 – Specification

- [x] Requirements interview
- [x] Wiki: vision, ubiquitous language, domain model, use cases, architecture, NFRs, DoD, testing, LLM, storage, UI
- [x] ADR-0001 … ADR-0009
- [x] AGENTS.md pointing to the wiki
- [x] Wiki approved by the user

## Phase 1 – Domain (TDD)

- [x] uv project skeleton (`pyproject.toml`, Python 3.14, ruff, mypy, pytest); verify all dependencies install on 3.14 — dependency resolution for all planned packages verified on 3.14 (2026-12-17)
- [x] Model: Project, Node, Timing, Effort, ChatMessage + invariants I1–I7
- [x] Operations and `apply_change_set` (all-or-nothing, origin check, promotion/demotion, move, cascade delete, cycles)
- [x] Derived values: kind, complete, status, progress, change markers

## Phase 2 – Storage and configuration

- [x] JSON project repository: atomic writes, revision check, trash, unreadable files, `schema_version`
- [x] Index cache with rebuild
- [x] Settings: file (mode 600) + env + CLI precedence with sources; masking
- [x] CLI entry point `planner` (flags from [10](10-storage-and-configuration.md)); prints resolved settings (server and browser in phase 3)

## Phase 3 – Application and API

- [x] Serialize saves per project — by running every route in the single event loop (ADR-0010), no lock needed
- [x] In-memory draft store; ProjectService (create, open, change, save, conflict, discard, trash)
- [x] REST API from [05](05-architecture.md) with TestClient tests
- [x] Static SPA serving
- [x] `planner` starts the server (host/port/log level) and opens the browser unless `--no-browser`

## Phase 4 – LLM

- [x] Provider factory (anthropic, openai, google, xai, local, scripted via `PLANNER_FAKE_LLM`)
- [x] System prompt and payload assembly
- [x] `respond` tool schema from domain models; tool loop with empty registry; retries; plain-text fallback
- [x] ChatService + `/chat` endpoint; `/settings/test-llm`
- [x] Optional smoke tests (`-m llm`)

## Phase 5 – Functional frontend (→ working prototype)

Before writing the implementation plan and before each frontend task (HTML, CSS, client-side JS/TS), consult the
`/modern-web-guidance` skill (`modern-web-guidance:modern-web-guidance`) for current platform patterns: dialogs and
popovers, forms and validation, accessibility, view transitions (zoom into composites), dark mode, performance.
Record any pattern it leads us to adopt in the phase 5 plan or an ADR.

- [x] Vite + React + TS skeleton, API client, i18n (en, it), build into `src/planner/static`
- [x] Onboarding and settings
- [x] Home grid
- [x] Project view: graph with layout function, zoom into composites, breadcrumb, header progress
- [x] Node card and manual graph editing
- [x] Draft UX: markers, unsaved indicator, save/discard, conflict dialog, leave confirmation
- [x] Chat panel
- [x] Playwright end-to-end flows

## Phase 6 – Visual design

- [x] Visual direction with `/impeccable` and `/design-taste-frontend`; `DESIGN.md` (world "Transit Line Diagram",
      display name **Linea**; product context in `PRODUCT.md`)
- [x] Apply design; accessibility pass (N9)

## Phase 7 – Documentation

- [ ] README (HTML, screenshots of the real app, quick start, provider setup, local LLM setup)
- [ ] Final AGENTS.md review

## Backlog (not scheduled)

- Streaming of the assistant message
- Native folder picker
- OS keychain for API keys
- Counter / session log for recurring activities
- SQL or NoSQL repository adapter
- LLM tools
- Desktop packaging

## Open points (deferred from reviews)

Findings that were judged minor and not fixed when found. Fix one by writing a failing test first, then tick it here with
the commit. Remove nothing: ticked items are the record.

**From phase 1 (domain)**

- [x] `new_project("   ")` raised a pydantic `ValidationError` instead of `DomainError(invalid_value)` — closed in phase 3
      (it surfaced as an HTTP 500 on `POST /api/projects`).
- [ ] Frozen models keep mutable list fields (`nodes`, `depends_on`, `chat`): an outside caller can append and bypass the
      invariants. Fix: `tuple[...]` fields.
- [ ] `parse_operations` coerces loosely: deadline `0` → 1970-01-01, a datetime string accepted as a date, `"yes"` as `true`
      for `completed`. Fix: strict date/bool types in operation models.
- [x] Derived values could recurse forever on a project that skipped `check_invariants` — closed in phase 2: the loader
      (`load_project`) always runs `check_invariants`.
- [x] Naive datetimes accepted — closed in phase 2: `AwareDatetime` in the domain.

**From phase 2 (storage and configuration)**

- [ ] Project files and `index.json` are written with mode `600` (temp file default) instead of the umask default; may lock
      out backup tools running as another user. Fix: keep the existing file's mode or use `0o666 & ~umask`.
- [ ] `os.replace` turns a symlinked `settings.json` or project file into a regular file. Fix: resolve the path first.
- [ ] A settings path that is a directory or unreadable raises a raw `OSError` traceback instead of exit code 2.
      Fix: catch `OSError` in `JsonSettingsStore.read_file`.
- [x] Concurrent saves of the same project can lose an update — closed in phase 3 by ADR-0010 (single event loop).
- [ ] A project file deleted between `glob` and `stat` (sync client, concurrent trash) crashes a listing.
- [ ] `--api-key` without a resolved provider is silently ignored. Fix: warn on stderr.
- [ ] Nits: `schema_version: true` or `0` is accepted as version 1; `mask_key` shows 6 of 10 characters of a 10-character key;
      no directory `fsync` after `os.replace` (durability only, never a torn file).

**From phase 3 (application and API)**

- [ ] Unexpected exceptions return Starlette's plain-text 500 instead of the `{"error": ...}` envelope (e.g. a NUL byte in
      a static path, `OSError` while writing the settings file). Fix: a generic handler returning `{"code": "internal"}`
      without echoing anything.
- [ ] Changing `projects_dir` by hand-editing `settings.json` while the server runs does not clear open drafts, so a
      draft could be saved into the new folder. Fix: store the folder in `Draft` and refuse a mismatch.
- [ ] An invalid `PLANNER_LOG_LEVEL` reaches uvicorn and crashes with a traceback (argparse does not check defaults
      against `choices`). Fix: validate it and exit 2.
- [ ] The browser timer fires even if uvicorn fails to bind the port, opening whatever already listens there.
- [x] `PUT /settings` writes any field it receives, including values whose current source is CLI or env, against UC14
      ("CLI values are not persisted") — closed in phase 5 on the UI side: the form sends only changed fields and
      disables cli/env ones. The server itself still accepts them.

**From phase 4 (LLM)**

- [ ] An LLM `update_node` can set `done_when` to `""` (only `add_node` is checked for origin `llm`). Fix: same check in
      the `UpdateNode` branch.
- [x] `PLANNER_FAKE_LLM` reloads the script on every request, so a multi-turn end-to-end script restarts at its first
      entry — closed in phase 5: one scripted model per script path for the process.
- [ ] The INFO log of an assistant call has model class and duration but not the attempt number promised by wiki 09.
- [ ] If the model answers with empty plain text after the reminder, the chat shows a blank assistant message. Fix: a
      fixed "no answer" text.
- [ ] The Google schema (unions of objects merged into one object, langchain-google-genai 4.6 drops `anyOf` branches) is
      verified offline only. Run `uv run pytest -m llm` with `GOOGLE_API_KEY` once.

**From phase 5 (functional frontend)**

- [ ] The node card and "Goal and context" panel: `autoFocus` runs before `show()`, so focus lands on Close; on close,
      focus goes to `<body>` instead of the node that opened the card (N9). Fix: focus after `show()`, remember the opener.
- [ ] Optimistic effort/completion/dependency values in the card revert to the value captured when the change was made;
      if a second rapid change fails after the first succeeded, the card shows a value the server does not have.
- [ ] Emptying the title in the node card leaves the field empty while the server keeps the old title (the header
      title field reverts correctly).
- [ ] The chat request shares the edit queue: while the assistant thinks (up to 120 s), Save and ticks wait for the reply
      although the server allows them. Decide: separate queue, or document it in wiki 11.
- [ ] The chat route cancels its inner task only on a client disconnect; if the route itself is cancelled (shutdown),
      the task may still apply its change set to the in-memory draft. Fix: `try/finally: task.cancel()`.
- [ ] `/projects/%E0` (malformed escape) throws in `decodeURIComponent` during render; no error boundary → blank page.
- [ ] If `GET /api/settings` fails at startup the page shows "Planner…" forever, with no error.
- [ ] The two-level rule is mirrored in the UI to choose which controls to show ("Move to…" targets, "Split" only on
      top-level activities). The server still validates; consider deriving it from the API or noting it in wiki 05.
- [ ] A second in-app navigation while the leave dialog is open replaces the pending answer; the first stays pending.
- [ ] If the assistant deletes the composite the user is zoomed into, the view keeps the stale zoom ("+ Add" fails
      with `unknown_node`). Fix: zoom out when the zoomed node disappears.
- [ ] `e2e/serve.mjs` never deletes its temporary folders; `ScriptedChatModel` pops `delays` only on the async path.
- [ ] Build warns about a single 500 kB+ chunk (harmless for a local app; split React Flow if it matters).

**From phase 6 (visual design)**

- [ ] Ceiling items the finish review left open (not defects): 45° octilinear routing of the lines; the goal named as
      the line's terminus; an animation handing the "you are here" marker to the next station when one is completed;
      interchange stations hinting at the inner (blue) line.
- [ ] The home card cannot name the next stop: `ProjectSummary` has no "next ready activity" field. Add it to the API
      (derived in the domain) before showing it; never compute it in the frontend.
- [ ] The inline project-title field in the band has no visible border at rest (edit-in-place pattern); judge against
      WCAG 1.4.11 in the next accessibility pass.
- [ ] Narrow widths are not designed: below ~1000px the project band and the chat column crowd the canvas.
- [ ] `e2e/review-fixes.spec.ts` "a dependency can be added and removed from the card" timed out once in about six
      full runs; not reproduced in 9 later runs. Watch for flakiness.
- [ ] design-taste-frontend's finish gate was not run: it targets marketing sites (one section per screen, photographs),
      not an app screen; its hover/press, single-system and contrast rules were applied by hand.

**Undecided (spec silent, revisit when the UI exists)**

- A project whose file became unreadable cannot be saved, even forced (N5: never rewrite an unreadable file), so its open
  draft is stuck; it also cannot be trashed (422).
- After a discard that keeps chat-only differences the view stays `dirty` (relevant once the chat exists, phase 4).
- After 20-message trimming the history can start with an assistant turn; unknown whether every provider accepts it
  (needs a live check).
- Two chat requests on the same project at once: both are answered, but a second change set that conflicts with the first
  (e.g. the same new id) fails with `llm_invalid` and its reply is lost.
- Discarding a draft whose file was trashed elsewhere returns `{"abandoned": true}` although the project was once saved.
- E2E runs on Chromium only; Firefox and Safari (N11) are not covered automatically.
- The canvas fits the view only when a level is first shown; nodes added later may land off-screen.
- A Cancel that arrives in the last 0.5 s, after the server applied the change set, shows the applied changes (the UI
  reloads the real state).

**Accepted limitations (decided, not bugs)**

- The index fingerprint is `(mtime_ns, size)`: an edit by another program that keeps the size and lands within the
  file system's mtime granularity shows a stale summary until the file changes again (ADR-0007 amendment).
- A server restart loses unsaved drafts (ADR-0005).
- `GET /api/projects` may rewrite `index.json` (it is only a cache).
- API keys are stored in plain text in the settings file, protected by mode `600` (ADR-0006).
