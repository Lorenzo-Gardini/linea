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

- [ ] Serialize saves per project (lock in the repository) — routes run in a threadpool
- [ ] In-memory draft store; ProjectService (create, open, change, save, conflict, discard, trash)
- [ ] REST API from [05](05-architecture.md) with TestClient tests
- [ ] Static SPA serving
- [ ] `planner` starts the server (host/port/log level) and opens the browser unless `--no-browser`

## Phase 4 – LLM

- [ ] Provider factory (anthropic, openai, google, xai, local, fake)
- [ ] System prompt and payload assembly
- [ ] `respond` tool schema from domain models; tool loop with empty registry; retries; plain-text fallback
- [ ] ChatService + `/chat` endpoint; `/settings/test-llm`
- [ ] Optional smoke tests (`-m llm`)

## Phase 5 – Functional frontend (→ working prototype)

- [ ] Vite + React + TS skeleton, API client, i18n (en, it), build into `src/planner/static`
- [ ] Onboarding and settings
- [ ] Home grid
- [ ] Project view: graph with layout function, zoom into composites, breadcrumb, header progress
- [ ] Node card and manual graph editing
- [ ] Draft UX: markers, unsaved indicator, save/discard, conflict dialog, leave confirmation
- [ ] Chat panel
- [ ] Playwright end-to-end flows

## Phase 6 – Visual design

- [ ] Visual direction with `/impeccable` and `/design-taste-frontend`; `DESIGN.md`
- [ ] Apply design; accessibility pass (N9)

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
