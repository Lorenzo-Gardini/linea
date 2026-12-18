# Open Points Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the open points recorded in `docs/wiki/plan.md` § Open points after phases 1–7, as decided by the user
on 2026-12-18.

**Architecture:** No new layers. Each task fixes one area in place, test-first, and ticks its items in plan.md.

**Spec:** `docs/wiki/plan.md` § Open points (the items themselves), plus the wiki page of each area. User decisions
(2026-12-18): licence **MIT**; design = narrow widths, goal as terminus, interchange hint, marker hand-off animation,
**not** 45° routing; "Undecided" list = apply the recommended rulings and run e2e on Firefox and WebKit too.

## Global Constraints

- Every fix that changes behaviour has a test that failed first (pytest, Vitest or Playwright).
- Domain rules stay in `src/planner/domain/`; the frontend renders what the API returns.
- Keep stored files compatible: `schema_version` stays 1 unless a migration is added.
- Tick each closed item in plan.md with "closed in open-points (2026-12-18)"; items that stay open keep their box and
  say why.
- Not doable here (stay open): live checks of Gemini, LM Studio and vLLM (no keys or local model on this machine).

## Review Focus

- Tuple fields in the domain: every place that builds or mutates `nodes`, `depends_on`, `chat` (operations, loader,
  ChatService, views, tests) → full suite + mypy.
- Strict parsing must still accept every file written so far (dates as `YYYY-MM-DD`, booleans as JSON booleans) →
  round-trip test on a saved fixture.
- File mode change must not loosen the settings file (still 600) → test.
- The draft/folder guard must not drop drafts of the current folder → test.
- Narrow layout must keep every action reachable at 390–1000px → Playwright at 800 and 390.

---

### Task 1: Domain strictness

Items: frozen models keep mutable lists; loose coercion (deadline `0`, datetime string as date, `"yes"` as bool); LLM
`update_node` can blank `done_when`.

- `nodes`, `depends_on`, `chat` become `tuple[...]` (JSON stays a list); `apply_change_set` builds tuples.
- `Deadline.date` accepts only a `date` or an ISO `YYYY-MM-DD` string; `completed` is `StrictBool`.
- `UpdateNode` from origin `llm` with `done_when` blank → `invalid_value` at that op.
- Tests: `test_project_lists_are_immutable`, `test_deadline_rejects_numbers_and_datetimes`,
  `test_completed_rejects_strings`, `test_llm_update_node_cannot_blank_done_when`, `test_saved_files_still_load`.

### Task 2: Storage and configuration hardening

Items: mode 600 on project files/index; symlinks replaced; settings path that is a directory or unreadable; file deleted
between glob and stat; `--api-key` without provider; nits (`schema_version` `true`/`0`, `mask_key` on short keys,
directory fsync).

- `write_atomic(path, text, mode=None)`: keep the existing file's mode, else `0o666 & ~umask`; settings keep 600.
- Write through symlinks: resolve the path before the temp file.
- `JsonSettingsStore.read_file`: `OSError` → `SettingsError` (CLI exit 2).
- Listing skips a file that vanished (`FileNotFoundError`).
- CLI warns on stderr when `--api-key` is given and no provider resolves.
- `schema_version` must be the int 1 (not bool); `mask_key` shows at most 3+3 characters and only for keys of 12+;
  fsync the directory after `os.replace` (best effort).
- Tests named after each item in `tests/adapters/test_hardening.py` and `tests/test_cli.py`.

### Task 3: API and CLI robustness

Items: plain-text 500; hand-edited `projects_dir` vs open drafts; invalid `PLANNER_LOG_LEVEL`; browser opened before bind;
chat inner task survives route cancellation.

- Generic exception handler → `{"error": {"code": "internal", "message": "unexpected error"}}`, 500, nothing echoed,
  logged with traceback.
- `Draft` records its folder; a draft from another folder is dropped on read (never saved elsewhere).
- Invalid `PLANNER_LOG_LEVEL` → exit 2 with a message.
- Open the browser from uvicorn's startup (after bind), not a timer.
- Chat route: `try/finally` cancels the inner task.
- Tests: `test_unexpected_error_uses_envelope`, `test_draft_from_other_folder_is_not_saved`,
  `test_invalid_log_level_env_exits_2`, `test_browser_opens_after_startup`, `test_chat_task_cancelled_with_route`.

### Task 4: LLM details

Items: attempt number in INFO log; blank plain-text reply; history starting with an assistant turn; scripted delays
on the sync path.

- Log `attempt n` per call; a blank final text becomes the translated-neutral message "(no answer)" in English from
  the server (`assistant gave no answer`), never an empty bubble; `build_messages` drops leading assistant turns
  after trimming; `ScriptedChatModel._generate` consumes its delay too.
- Tests: `test_log_includes_attempt`, `test_blank_text_reply_is_replaced`, `test_history_never_starts_with_assistant`,
  `test_sync_invoke_keeps_delays_aligned`.

### Task 5: Next stop on the home card

Item: the home card cannot name the next stop.

- Domain: `next_ready(project) -> Node | None` (first ready activity in layout-independent order: top-level order of
  ids, inner first when its parent is ready). `ProjectSummary.next_ready_title: str | None`.
- Home card shows "Next stop: <title>" with the yellow marker.
- Tests: `test_next_ready_*` (domain), `test_summary_has_next_ready_title`, e2e home card text.

### Task 6: Frontend robustness

Items: card focus on open/close; optimistic revert to stale values; emptied card title; malformed URL; settings load
failure; leave dialog double navigation; stale zoom after composite deletion; serve.mjs temp dirs; 500 kB chunk; chat
shares the edit queue (ruling: accepted and documented: Save and ticks wait while the assistant thinks; Cancel frees
them); UI mirrors the two-level rule (ruling: accepted, documented in wiki 05: the UI hides controls the server would
reject, the server still validates).

- Card: focus the first field after `show()`, return focus to the opener's node on close.
- Optimistic values revert to the current server view, not the captured one; an emptied title reverts on blur.
- `parseRoute` never throws (`not_found`); an error boundary shows a translated error page.
- Settings load failure shows a translated error with Retry.
- A second navigation while the leave dialog is open is ignored until it answers.
- Zoom resets to the top level when the zoomed node disappears.
- serve.mjs removes its temp folder on exit; Vite splits React Flow into its own chunk.
- Tests: Vitest for `parseRoute`; Playwright for focus, title revert, settings failure (route aborted), stale zoom.

### Task 7: Narrow widths and the line's finishing touches

Items: narrow widths; goal as terminus; interchange hints the inner line; "you are here" hand-off animation; title field
border at rest (WCAG 1.4.11).

- ≤1000px: chat becomes a collapsible drawer over the canvas (closed by default), band wraps to two rows; ≤640px: the
  node card takes the full width; every action reachable.
- The last station of the top-level main chain is followed by a terminus label naming the project goal (or title when
  the goal is empty).
- Interchange stations get an inner ring in the inner-line colour.
- Completing an activity animates its station fill and the next ready station's marker (one 300 ms authored moment,
  none under reduced motion).
- The band title field shows a 1px rule at rest.
- Playwright at 800×900 and 390×844: every header action and the chat are reachable; screenshots inspected.

### Task 8: Undecided rulings, cross-browser e2e, licence, docs

- Canvas refits when the number of nodes in the level changes.
- Record the accepted rulings in wiki 05/11 and move them from "Undecided" to "Accepted limitations".
- Playwright projects for Firefox and WebKit (same specs); install browsers; fix what differs.
- `LICENSE` (MIT, 2026, Lorenzo Gardini); README licence line; regenerate README screenshots if the UI changed.
- Gate: backend + frontend checks + e2e on three browsers.
