# 11 – User interface

Functional description. The visual direction (the "Transit Line Diagram" world: palette, type, the line and station
signature, motion) was chosen in phase 6 and is recorded in [`DESIGN.md`](../../DESIGN.md); product context in
[`PRODUCT.md`](../../PRODUCT.md). The app's display name is **Linea**; technical names stay `planner`.

## Screens

**Onboarding** (first launch, UC1): one question, the projects folder, with a suggested path and a "create folder" option.
Then a short prompt to configure an LLM provider (skippable; manual planning works without it).

**Home** (UC2): grid of project cards, newest first; "New project" card first; settings entry in the header.

```
┌ Planner ─────────────────────────────────────────── ⚙ ┐
│ ┌───────────┐ ┌──────────────┐ ┌──────────────┐        │
│ │    +      │ │ Run a 10 km  │ │ Change job   │        │
│ │ New       │ │ Beginner,…   │ │ Move to…     │        │
│ │ project   │ │ ▓▓▓░░░ 21 %  │ │ ▓░░░░░  8 %  │        │
│ │           │ │ 2/12 · 3 ready│ │ 1/14 · 1 ready│       │
│ │           │ │ 2 days ago ⋯ │ │ 1 week ago ⋯ │        │
│ └───────────┘ └──────────────┘ └──────────────┘        │
└────────────────────────────────────────────────────────┘
```

**Project** (UC4–UC10):

```
┌ ← Home  Run a 10 km race      2/12 · 21 %   ● unsaved  [Discard] [Save] ┐
│ Project › Training plan                                   │ Chat         │
│                                                           │              │
│        ┌────────┐                                         │ assistant: … │
│   ┌──► │ Shoes  │ (secondary, row above)                  │ user: …      │
│   │    └────────┘                                         │ +3 · 2 · 1   │
│ ┌──────┐   ┌──────────────┐   ┌──────────┐                │              │
│ │Visit ├──►│ Training plan├──►│ 10 km    │  main chain    │              │
│ │ ✓    │   │ 1/8 · 10 %   │   │ race     │                │              │
│ └──────┘   └──────────────┘   └──────────┘                │ [ message  ] │
│ [+]                                                       │              │
└───────────────────────────────────────────────────────────┴──────────────┘
```

- **Header**: back to home, editable title, project progress, unsaved indicator, Discard, Save (Cmd/Ctrl+S).
- **Breadcrumb**: `Project › <composite>`; Esc or the breadcrumb zooms out.
- **Canvas** (React Flow): pan and zoom; layout is automatic ([ADR-0009](adr/0009-automatic-layout.md)); nodes cannot be repositioned permanently.
- **Chat panel**: right side, collapsible; "thinking" state with cancel; change summary line after each applied change set.
- **Card**: side drawer opened by clicking an activity (or "Details" on a composite): SMART fields, effort selector,
  timing editor (none / deadline / cadence), checkbox (activities) or progress (composites), "Split into sub-activities",
  "Move to…", "Delete".

## Node appearance (functional)

| State | Must convey |
|---|---|
| Activity, completed | green, check icon |
| Activity, ready | emphasised as "do next", ready icon |
| Activity, waiting | de-emphasised, waiting icon |
| Composite | its progress (fraction + percent) and a "zoom in" affordance; green when complete |
| Effort | traffic-light dot **plus** label (Low / Medium / High) |
| Not verifiable yet | small warning when `done_when` is empty |
| Change markers | `added` / `modified` badge and accent border; `deleted` as a dashed ghost; cleared on save |

## Layout

Per level: layers by longest-path depth (left → right). The main chain (longest path; ties broken by node id) occupies the
central row; other nodes alternate above and below, close to their predecessors. Pure function in `frontend/src/layout/`, unit-tested.

## Keyboard

Tab through nodes in layout order; Enter opens (card or zoom); Space toggles completion of a focused activity;
Delete removes the selection (with confirmations as in UC8); Esc closes card / zooms out; Cmd/Ctrl+S saves.

## Implementation notes (phase 5)

- **Header**: the project title is an inline text field; "Goal and context" opens a side panel to edit both by hand
  (UC3 AC7). "Unsaved changes" appears whenever the draft differs from the saved version; Save and Discard are disabled
  otherwise.
- **Leaving with unsaved changes** (UC10 AC2) offers *Stay*, *Leave* and *Save and leave*. *Leave* keeps the server-side
  draft (it lasts until Planner stops), except for a never-saved project, which is abandoned. Closing the tab triggers the
  browser's own prompt (`beforeunload`).
- **Composites**: clicking one zooms in; its "Details" button opens its card. Keyboard: Tab focuses nodes in layout
  order; on a focused node Enter opens (card or zoom), Space ticks an activity, Delete/Backspace deletes (with the UC8
  confirmations); Esc closes the card, then zooms out. A selected arrow is removed with Delete/Backspace.
- **Markers** need a saved version: a never-saved project shows none.
- **The line** ends at the goal: a terminus bar after the last station of the top-level main chain, labelled with the
  project goal (or title). Interchanges (composites) show a small bar in the inner line's colour. Completing an
  activity fills its station and the next stop's marker arrives (one 420 ms moment, none under reduced motion).
- **Narrow windows** (≤1000px): the chat is a drawer over the canvas, closed by default; the band wraps and the title
  takes its own row. ≤640px: an open card covers the canvas. Phones are not a target (the graph needs panning).
- **While the assistant thinks**, other edits (ticks, Save) wait in the same queue and run when the reply arrives or
  when the user cancels: changes always reach the server in the order they were made (accepted trade-off).
- **Chat panel**: Enter sends, Shift+Enter adds a line; Cancel aborts the request (the message stays, nothing is
  applied); an empty new project opens with the message box focused (UC3 AC1).

### Web platform patterns (Modern Web Guidance, consulted 2026-12-17)

- Confirmations, the conflict question and the leave question: native modal `<dialog>` via `showModal()`, titled by its
  `<h1>`, safe choice first and focused, `<form method="dialog">` buttons; no ARIA dialog roles or focus traps.
- Node card and "Goal and context": non-modal `<dialog>` opened with `show()`, with a visible Close button.
- Menus ("⋯" on a home card, "Move to…"): `popover` elements toggled by `popovertarget`, placed with CSS anchor
  positioning.
- Forms: native constraint validation, `:user-invalid` styling, hints above inputs linked with `aria-describedby`.
- Zoom: `document.startViewTransition` (instant under `prefers-reduced-motion`); focus then moves to the breadcrumb's
  current level.
- Theme: `color-scheme: light dark` with `light-dark()` tokens; native `<progress>` coloured with `accent-color`.
