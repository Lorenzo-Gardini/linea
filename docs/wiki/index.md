# Planner Wiki

The single source of truth for **what** Planner is, **why** it exists and **how** it is built.
Code follows the wiki; when they disagree, either the code is wrong or the wiki must be updated in the same change.

## What Planner is (one paragraph)

The app's display name is **Linea** (since phase 6); "Planner" / `planner` remains the technical name of the package,
the command and these pages. User-facing overview: the [README](../../README.md).


Planner is a local web application that turns a personal goal (work, health, relationships, …) into a plan of
SMART, verifiable activities. The plan is a **DAG** (directed acyclic graph) of activities, at most **two levels deep**:
a top-level node may be a *composite* that contains its own small DAG. A chat connected to an LLM creates and edits
the plan; the user reviews the changes in a **draft**, edits by hand when needed, ticks activities as done and
**saves** to JSON files in a folder of their choice.

## How to use this wiki

**Humans and LLM agents alike:**

1. Read [01 – Vision and goals](01-vision-and-goals.md) and [02 – Ubiquitous language](02-ubiquitous-language.md) first.
   Every term in the glossary is used verbatim in code, UI copy, prompts and tests.
2. Then read the page for the area you are touching (table below).
3. Check [plan.md](plan.md) for the current phase and the next open task.
4. Before finishing any task, apply the [Definition of Done](07-definition-of-done.md), which includes updating this wiki.

**Rules for changing the wiki:**

- A decision that changes architecture, data format or a domain rule gets a new **ADR** in [adr/](adr/)
  (copy the format of an existing one; number sequentially). An ADR that replaces another marks the old one
  `Superseded by ADR-XXXX`; never delete ADRs.
- New domain terms go in the glossary *before* they appear in code.
- Tick tasks in `plan.md` only when they meet the Definition of Done.
- Review findings that are not fixed immediately go in `plan.md` § Open points, never only in a chat or a scratch file.
- The wiki is written in English. Keep pages short; link instead of repeating.

## Page map

| Page | Read it when you work on |
|---|---|
| [01 – Vision and goals](01-vision-and-goals.md) | anything; scope questions |
| [02 – Ubiquitous language](02-ubiquitous-language.md) | anything; naming |
| [03 – Domain model](03-domain-model.md) | domain rules, operations, progress, statuses |
| [04 – Use cases](04-use-cases.md) | features and their acceptance criteria |
| [05 – Architecture](05-architecture.md) | module layout, ports, API, data flow |
| [06 – Non-functional requirements](06-non-functional-requirements.md) | security, performance, accessibility, i18n |
| [07 – Definition of Done](07-definition-of-done.md) | finishing any task |
| [08 – Testing strategy](08-testing-strategy.md) | writing tests |
| [09 – LLM integration](09-llm-integration.md) | providers, prompts, change sets, tools |
| [10 – Storage and configuration](10-storage-and-configuration.md) | file formats, settings, CLI flags |
| [11 – User interface](11-user-interface.md) | screens and interactions |
| [adr/](adr/) | why a decision was made |
| [plan.md](plan.md) | what to do next |

## Status

Phase 0 (specification). See [plan.md](plan.md).
