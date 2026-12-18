# 03 – Domain model

Terms are defined in [02 – Ubiquitous language](02-ubiquitous-language.md). The domain is pure Python
(no I/O, no framework besides Pydantic for value validation, see [ADR-0003](adr/0003-hexagonal-architecture.md)).

## Aggregate: Project

```
Project (aggregate root)
├── id: UUID
├── title: str                    (non-empty)
├── goal: str
├── context: str
├── nodes: list[Node]
├── next_node_seq: int            (next free number for NodeId)
├── revision: int                 (0 = never saved)
├── created_at, updated_at: datetime with timezone (ISO 8601; naive values are rejected)
└── chat: list[ChatMessage]

Node (entity, identity = NodeId)
├── id: NodeId                    ("n" + positive int, e.g. "n12"; see ADR-0001)
├── parent_id: NodeId | None
├── title: str                    (non-empty)
├── description: str
├── done_when: str
├── relevance: str
├── effort: Effort                (low | medium | high; default medium)
├── timing: Timing                (default none)
├── completed: bool               (meaningful only for activities; always false on composites)
└── depends_on: list[NodeId]      (predecessors, siblings only)

Timing (value object, tagged union on "kind")
├── {kind: "none"}
├── {kind: "deadline", date: "YYYY-MM-DD"}
└── {kind: "cadence", text: str}  (non-empty, e.g. "3× per week", "when possible, on weekends")

ChatMessage (value object): role (user | assistant), content, created_at
```

Example node:

```json
{
  "id": "n4", "parent_id": "n2",
  "title": "Run three times a week",
  "description": "Easy-pace runs of 20–30 minutes following the plan in n3.",
  "done_when": "Ran at least 3 times per week for 4 consecutive weeks",
  "relevance": "Builds the aerobic base needed for the 10 km race.",
  "effort": "high",
  "timing": {"kind": "cadence", "text": "3× per week"},
  "completed": false,
  "depends_on": ["n3"]
}
```

## Invariants (always true after any accepted change set)

| ID | Invariant |
|---|---|
| I1 | Node ids are unique, match `^n[1-9][0-9]*$`, and their number is `< next_node_seq`. |
| I2 | `parent_id`, if set, references an existing node whose own `parent_id` is `None` (max two levels). |
| I3 | `depends_on` references existing nodes with the **same** `parent_id` as the node; no self-reference; no duplicates. |
| I4 | Within each level, dependencies are acyclic. |
| I5 | A composite (node with ≥1 child) has `completed = false`. |
| I6 | `title` is non-empty for the project and every node. |
| I7 | `effort` and `timing` are valid values; a deadline is a valid calendar date; cadence text is non-empty. |

`done_when` is **not** a hard invariant (a user may add a node by hand and fill it later). An activity with an empty
`done_when` is flagged in the UI as "not verifiable yet". The LLM response schema requires it for every activity it creates
([09](09-llm-integration.md)), and `apply_change_set` with origin `llm` rejects an `add_node` with a blank `done_when`, or an `update_node` that
blanks it (`invalid_value`). Collections (`nodes`, `depends_on`, `chat`) are immutable tuples; a deadline is only a
date (`YYYY-MM-DD`, no numbers or date-times) and `completed` only a JSON boolean.

## Derived values (never stored)

**Kind.** `COMPOSITE` if the node has at least one child, otherwise `ACTIVITY`.

**Complete.**
- activity: `completed`
- composite: all children complete (a composite always has ≥1 child by definition)

**Status** of an incomplete node: `READY` if every predecessor is complete **and**, for an inner node, its parent's
predecessors are all complete; otherwise `WAITING`. A complete node has status `COMPLETED`.
Rationale: "B depends on A" at top level applies to every child of B ([ADR-0008](adr/0008-graph-structure.md)).
Statuses are informational only: ticking a waiting activity is allowed (soft dependencies).

**Progress** of a set of nodes (the whole project, or one composite):
- `total` = number of activities (leaves) in the set, at any depth
- `done` = number of complete activities among them
- `percent` = `round(100 × Σ weight(done leaves) / Σ weight(all leaves))`, weights `low=1, medium=2, high=3`
- empty set → `0/0`, `0 %`

Composite effort is informational and not used in the percentage. Example: top level has A (activity, low, done),
B (composite with 10 activities, 1 done) and C (activity, medium, open) → fraction `2/12`, percent weighted by the 12 leaves' efforts.

**Change marker** of a node, comparing draft with saved version:
- `added`: exists only in the draft
- `deleted`: exists only in the saved version (rendered as a ghost in its former level; if its parent is also deleted, only the parent's ghost is shown)
- `modified`: exists in both and differs in any field **except** `completed`
- none otherwise. A project never saved has no markers.

Markers reflect all unsaved changes regardless of origin (simpler and still answers "what will Save change").

## Operations

Every change to a project, from the LLM or the user, is an operation inside a **change set**.
A change set is applied in order on a copy of the draft; each operation checks its own references when applied
(parent, dependencies, siblings, depth), so an operation may only reference nodes that exist at that point: add a node
before depending on it;
invariants I1–I7 are checked at the end. **Any failure rejects the whole change set** and the draft stays unchanged.
Errors carry a code, a readable message and the index of the failing operation.

| Operation | Payload | Semantics |
|---|---|---|
| `add_node` | `node`: all Node fields except `completed` | `id` must be new and its number `≥ next_node_seq`; afterwards `next_node_seq = max(id)+1`. `completed` starts false. If the parent was an activity, it becomes a composite and its `completed` is reset to false (promotion). |
| `update_node` | `id`, `changes`: subset of `title, description, done_when, relevance, effort, timing` | Replaces the given fields. Cannot change `id`, `parent_id`, `completed`, `depends_on`. |
| `move_node` | `id`, `parent_id` (NodeId or null) | Re-parents the node. Rejected if the node has children and the target is not null (would exceed two levels). Removes every dependency between the node and its **former** siblings, in both directions. Promotion rule applies to the target parent. If the former parent is left without children it becomes an activity with `completed = false`. `completed` of the moved node is preserved. |
| `delete_node` | `id` | Deletes the node and its children, and removes them from every `depends_on`. Former-parent demotion rule as in `move_node`. |
| `add_dependency` | `id`, `depends_on` | Adds a predecessor (must be a sibling; must not create a cycle). |
| `remove_dependency` | `id`, `depends_on` | Removes a predecessor (no-op error if absent). |
| `update_project` | `changes`: subset of `title, goal, context` | Replaces project fields. |
| `set_completed` | `id`, `completed: bool` | Only from origin `user`; only on activities. |

Error codes (`ErrorCode`): `invalid_value` (a field fails validation), `duplicate_id`, `id_sequence`
(new id below `next_node_seq`, or existing id not below it), `unknown_node`, `depth_exceeded` (third level, moving a
composite under a node, or a node under itself), `not_sibling`, `self_dependency`, `duplicate_dependency`,
`dependency_absent`, `cycle`, `composite_completed`, `not_activity` (`set_completed` on a composite), `forbidden_origin`
(`set_completed` from the LLM). Raw operations are parsed with `parse_operations`, which reports invalid input as
`invalid_value` with the index of the offending operation. Percentages round half up (12.5 % → 13 %).

Example LLM change set:

```json
[
  {"op": "add_node", "node": {"id": "n7", "parent_id": null, "title": "Recovery week",
    "description": "...", "done_when": "7 days with no run longer than 20 minutes",
    "relevance": "...", "effort": "low", "timing": {"kind": "none"}, "depends_on": ["n2"]}},
  {"op": "add_dependency", "id": "n5", "depends_on": "n7"},
  {"op": "update_project", "changes": {"context": "Beginner runner. 3 free evenings/week. Sensitive left knee."}}
]
```

## Draft lifecycle

```
            open project                         Save (revision matches)
 [Saved] ───────────────► [Draft = copy] ───────────────────────────────► [Saved, revision+1]
                              │   ▲                    │
          change sets (user/llm)  │                    │ Save (revision differs) → Conflict: overwrite | reload
                              ▼   │                    │
                          [Draft modified] ── Discard ─┘→ plan reverts to Saved; chat kept
```

- A new project exists only as a draft (revision 0) until its first save creates the file. Its title starts as
  "New project" (in the UI language) to satisfy I6.
- Discarding a never-saved project abandons it: the draft is dropped and the user returns home.
- The draft remembers the `revision` it was based on; save fails with a conflict if the file on disk has a different one.
- Chat messages are appended to the draft and saved with it; Discard keeps them.

### Next stop

`next_ready(project)` is the first **ready** activity, walking the top level by dependency depth (longest path from the
level's sources), then by numeric id, and entering a ready composite (same order inside) before moving on. `None` when
nothing is ready. The home screen shows it as "Next stop"; the index caches it (index schema 2).
