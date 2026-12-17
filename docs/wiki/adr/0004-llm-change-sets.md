# ADR-0004 – LLM edits as validated change sets

- **Status:** Accepted · 2026-12-17

## Context
The LLM must create and modify the plan, but only the plan; untouched nodes must keep their state (notably completion);
partial or invalid edits must never corrupt the draft; tools may be added later.

## Decision
The LLM answers by calling a single terminal tool `respond(message, operations)`. Operations are the domain operations
(minus `set_completed`), applied as an all-or-nothing change set and validated by the domain. Invalid sets are returned to
the model with the error (max 2 retries). Future tools join the same tool-calling loop and are read-only with respect to the draft.

## Alternatives
1. **Model rewrites the full project JSON, server diffs it**: simplest prompt, but token-heavy, can silently drop fields or
   completion, and changes are hard to attribute.
2. **One tool call per operation**: natural tool use, but edits arrive piecemeal (partial application, harder atomicity) and
   weaker local models handle long tool chains poorly.
3. **Single structured change set (chosen)**: atomic, auditable, schema generated from the domain models.

## Consequences
Requires a model with tool calling (all supported providers; for local servers it depends on the model).
Plain-text answers are tolerated as clarifications after one retry.

**Amended 2026-12-17 (phase 4):** the domain itself rejects an `add_node` with a blank `done_when` when the origin is
`llm` (models may ignore schema constraints); the tool schema is sent in a portable form (inlined `$ref`s, `anyOf`,
no `discriminator`); the model is forced to call a tool (`tool_choice="any"`) except for `local` servers. Tests use a
scripted chat model selected by `PLANNER_FAKE_LLM`, not a `fake` provider value.
