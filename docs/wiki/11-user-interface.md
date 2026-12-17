# 11 – User interface

Functional description. The visual direction (palette, type, motion) is decided in phase 6 with the `/impeccable` and
`/design-taste-frontend` skills and recorded in `DESIGN.md`; this page will link to it.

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
