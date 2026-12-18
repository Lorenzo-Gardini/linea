# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

One person, on their own computer, planning their own personal goals (health, work, relationships, learning). The
author builds it for their own goals first, and publishes it so other people can run it on their machines: the UI and
README must work for someone who has never seen it and has not read the code. Users are comfortable launching a
command (`uv run planner`) but are not assumed to know project-management vocabulary.

## Product Purpose

Turns a goal stated in the user's own words into a small plan of SMART activities arranged as a two-level dependency
graph, so the user always sees what to do next, ticks activities as they are done, and watches progress grow. The LLM
asks clarifying questions, then proposes plans and changes; the user decides, edits by hand, and is the only one who
marks work as completed. Success: from an empty folder, a new user launches the app, describes a goal, answers the
questions and saves a verifiable plan without reading documentation beyond the README
(docs/wiki/01-vision-and-goals.md).

## Positioning

A calm, local, single-person planner that applies project-management rigour (work breakdown, dependencies, an
observable "done when" for every activity) to personal goals, with an LLM that is only a planning assistant: it can
edit the plan but never record progress, and every change is a draft until the user saves.

## Operating Context

- Runs locally (FastAPI serving a React SPA on 127.0.0.1); data are JSON files in a folder the user chooses.
- Sessions: write the goal in the chat, answer questions, review the generated graph, adjust by hand, save; later
  return to tick activities and refine.
- Works with Anthropic, OpenAI, Google, xAI or a local OpenAI-compatible server; also usable with no LLM at all.
- UI in English and Italian.

## Capabilities and Constraints

- Two levels only: top-level nodes and the activities inside a composite; dependencies only between siblings.
- Terms are fixed by docs/wiki/02-ubiquitous-language.md (activity, composite, done-when, effort, ready, waiting,
  draft, save, discard…) and must be used verbatim in UI copy.
- Effort is shown as a traffic light with its label; status and effort never by colour alone.
- Requirements, use cases and non-functional requirements: docs/wiki/ (01, 04, 06, 11).

## Brand Commitments

- Display name: **Linea** (chosen 2026-12-18, replacing the working name "Planner"). The technical names stay
  `planner` (Python package, `uv run planner` command, `PLANNER_*` variables, folders).
- No logo, palette or tone of voice existed before phase 6.

## Evidence on Hand

- No users, testimonials, screenshots or metrics exist yet; nothing of the kind may be invented.
- Real example content: the e2e scripts in frontend/e2e/ (a 10 km running plan).

## Product Principles

1. The next step is visible at a glance; density never hides it.
2. The user records reality: nothing blocks ticking, and the assistant never touches progress.
3. Nothing is lost: drafts are explicit, saves are deliberate, deletions are recoverable.
4. Every activity is verifiable: a vague activity is a defect, not a style.
5. Local and private by default: no account, no cloud, keys never leave the server.

## Accessibility & Inclusion

WCAG 2.2 AA: contrast, every action reachable by keyboard, effort and status never conveyed by colour alone,
`prefers-reduced-motion` respected (docs/wiki/06 N9). No further specific needs established.
