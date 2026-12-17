# Phase 1 – Domain Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A pure, fully tested Python domain for Planner: project/node model, invariants, all-or-nothing change sets, and derived values (kind, completion, status, progress, change markers).

**Architecture:** `src/planner/domain/` only, no I/O. Pydantic v2 models (ADR-0003) validate field values; structural invariants are checked by an explicit function after every change set. All functions are pure: they return new `Project` objects and never mutate their input.

**Tech Stack:** Python 3.14, uv, Pydantic ≥ 2.12, pytest + pytest-cov, ruff, mypy (strict, pydantic plugin).

**Spec:** `docs/wiki/03-domain-model.md` (primary), `docs/wiki/02-ubiquitous-language.md`, `docs/wiki/adr/0001-node-identifiers.md`, `docs/wiki/adr/0003-hexagonal-architecture.md`, `docs/wiki/adr/0008-graph-structure.md`, `docs/wiki/07-definition-of-done.md`, `docs/wiki/08-testing-strategy.md`.

## Global Constraints

- `requires-python = ">=3.14"`; only runtime dependency in this phase: `pydantic>=2.12`.
- `planner.domain` imports only stdlib and pydantic. No I/O, no clock reads, no randomness except in `new_project`.
- Names follow the ubiquitous language verbatim (`Project`, `Node`, `Effort`, `Timing`, `done_when`, `depends_on`, `NodeKind.ACTIVITY/COMPOSITE`, `Status.READY/WAITING/COMPLETED`, `ChangeMarker.ADDED/MODIFIED/DELETED`, `Origin.USER/LLM`).
- Node id format `^n[1-9][0-9]*$`; effort weights `low=1, medium=2, high=3`.
- Every failure surfaces as `DomainError(code, message, op_index)`; pydantic `ValidationError` never escapes the domain's public functions.
- Domain functions do not touch `updated_at`/`revision` (the application layer does on save).
- Coverage of `planner.domain` ≥ 95 %; `ruff check`, `ruff format --check`, `mypy src` clean.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

- An LLM reusing the id of a deleted node (`n3` when `next_node_seq` is 9) must be rejected with `id_sequence`, never silently accepted → test in Task 5.
- A change set that fails at operation 3 of 5 must leave the input project object exactly as it was (no partial mutation) → test in Task 5.
- Moving a node under itself, under its own child, or moving a composite under any node must be rejected (`depth_exceeded`/`unknown_node`), not produce a corrupt tree → test in Task 6.
- Invalid values in raw operations (deadline `2027-02-30`, empty cadence text, effort `"huge"`) must raise `DomainError(invalid_value, op_index=i)`, not a pydantic `ValidationError` → test in Task 5.
- A whitespace-only title (`"   "`) counts as empty and is rejected for nodes and the project → test in Task 2.

---

## File structure

```
pyproject.toml
src/planner/__init__.py
src/planner/domain/__init__.py      # re-exports the public API below
src/planner/domain/errors.py        # ErrorCode, DomainError
src/planner/domain/model.py         # Effort, Timing*, Node, NewNode, ChatMessage, Project, new_project
src/planner/domain/invariants.py    # check_invariants
src/planner/domain/derived.py       # NodeKind, Status, Progress, ChangeMarker, kind/is_complete/status/progress/change_markers
src/planner/domain/operations.py    # Operation models, Origin, parse_operations, apply_change_set
tests/builders.py                   # node(), project() test builders
tests/domain/test_model.py
tests/domain/test_invariants.py
tests/domain/test_derived.py
tests/domain/test_operations.py
tests/domain/test_operations_structure.py
tests/domain/test_change_markers.py
```

---

### Task 1: Project skeleton

**Files:**
- Create: `pyproject.toml`, `src/planner/__init__.py`, `src/planner/domain/__init__.py`, `tests/__init__.py`, `tests/domain/__init__.py`, `tests/test_skeleton.py`
- Modify: `docs/wiki/plan.md` (tick the skeleton task)

**Interfaces:**
- Produces: importable package `planner`; `uv run pytest`, `uv run ruff check`, `uv run mypy src` work.

- [ ] **Step 1: Create `pyproject.toml`**

uv project `planner`, version `0.1.0`, `requires-python = ">=3.14"`, dependencies `["pydantic>=2.12"]`, dependency group `dev = ["pytest", "pytest-cov", "ruff", "mypy"]`, build backend `uv_build` with `src` layout. Tool config:
- `[tool.ruff]` `line-length = 100`, `target-version = "py314"`; `[tool.ruff.lint] select = ["E","F","I","B","UP","SIM","RUF"]`
- `[tool.mypy]` `strict = true`, `plugins = ["pydantic.mypy"]`, `files = ["src"]`
- `[tool.pytest.ini_options]` `testpaths = ["tests"]`, `addopts = "-q"`

No console script yet (phase 2).

- [ ] **Step 2: Write the smoke test**

```python
# tests/test_skeleton.py
def test_package_imports():
    import planner.domain  # noqa: F401
```

- [ ] **Step 3: Sync and run**

Run: `uv sync && uv run pytest && uv run ruff check && uv run ruff format --check && uv run mypy src`
Expected: 1 passed; ruff and mypy report no issues.

- [ ] **Step 4: Tick `uv project skeleton …` in `docs/wiki/plan.md`**, adding the note "dependency resolution for all planned packages verified on 3.14 (2026-12-17)".

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml uv.lock src tests docs/wiki/plan.md
git commit -m "chore: uv project skeleton for Python 3.14"
```

---

### Task 2: Value objects, Node and Project models (field-level rules I6, I7, id format)

**Files:**
- Create: `src/planner/domain/errors.py`, `src/planner/domain/model.py`, `tests/builders.py`, `tests/domain/test_model.py`

**Interfaces:**
- Produces (`errors.py`):
  - `class ErrorCode(StrEnum)`: `INVALID_VALUE="invalid_value"`, `DUPLICATE_ID="duplicate_id"`, `ID_SEQUENCE="id_sequence"`, `UNKNOWN_NODE="unknown_node"`, `DEPTH_EXCEEDED="depth_exceeded"`, `NOT_SIBLING="not_sibling"`, `SELF_DEPENDENCY="self_dependency"`, `DUPLICATE_DEPENDENCY="duplicate_dependency"`, `DEPENDENCY_ABSENT="dependency_absent"`, `CYCLE="cycle"`, `COMPOSITE_COMPLETED="composite_completed"`, `NOT_ACTIVITY="not_activity"`, `FORBIDDEN_ORIGIN="forbidden_origin"`
  - `class DomainError(Exception)` with attributes `code: ErrorCode`, `message: str`, `op_index: int | None = None`
- Produces (`model.py`):
  - `NodeId = Annotated[str, StringConstraints(pattern=r"^n[1-9][0-9]*$")]`
  - `Title` = str that must contain a non-whitespace character
  - `class Effort(StrEnum)`: `LOW="low"`, `MEDIUM="medium"`, `HIGH="high"`
  - `TimingNone(kind: Literal["none"])`, `TimingDeadline(kind: Literal["deadline"], date: datetime.date)`, `TimingCadence(kind: Literal["cadence"], text: non-empty str)`; `Timing = Annotated[TimingNone | TimingDeadline | TimingCadence, Field(discriminator="kind")]`
  - `class NewNode(BaseModel)`: `id: NodeId`, `parent_id: NodeId | None = None`, `title: Title`, `description: str = ""`, `done_when: str = ""`, `relevance: str = ""`, `effort: Effort = Effort.MEDIUM`, `timing: Timing = TimingNone()`, `depends_on: list[NodeId] = []`
  - `class Node(NewNode)`: `completed: bool = False`
  - `class Role(StrEnum)`: `USER="user"`, `ASSISTANT="assistant"`; `class ChatMessage(BaseModel)`: `role: Role`, `content: str`, `created_at: datetime`
  - `class Project(BaseModel)`: `id: UUID`, `title: Title`, `goal: str = ""`, `context: str = ""`, `nodes: list[Node] = []`, `next_node_seq: int = 1` (≥ 1), `revision: int = 0` (≥ 0), `created_at: datetime`, `updated_at: datetime`, `chat: list[ChatMessage] = []`; methods `node(node_id: str) -> Node` (raises `DomainError(UNKNOWN_NODE)`), `children_of(parent_id: str | None) -> list[Node]` (in `nodes` order)
  - `def new_project(title: str, now: datetime) -> Project` (uuid4, `created_at = updated_at = now`)
  - All models `model_config = ConfigDict(frozen=True, extra="forbid")`.
- Produces (`tests/builders.py`):
  - `def node(id: str, parent: str | None = None, *, deps: Sequence[str] = (), completed: bool = False, effort: str = "medium", title: str | None = None, **fields: Any) -> Node` (title defaults to `f"Task {id}"`)
  - `def project(*nodes: Node, next_node_seq: int | None = None, **fields: Any) -> Project` (fixed UUID and timestamps; `next_node_seq` defaults to max id number + 1, or 1)

- [ ] **Step 1: Write the failing tests**

```python
# tests/domain/test_model.py
import pytest
from pydantic import ValidationError
from planner.domain.model import Node, Project, Effort, TimingDeadline, TimingCadence, TimingNone
from tests.builders import node, project

@pytest.mark.parametrize("bad", ["n0", "x1", "n01", "n", "1", "N1"])
def test_node_id_format_rejected(bad):
    with pytest.raises(ValidationError):
        node(bad)

@pytest.mark.parametrize("bad", ["", "   ", "\n\t"])
def test_blank_node_title_rejected(bad):
    with pytest.raises(ValidationError):
        node("n1", title=bad)

def test_blank_project_title_rejected():
    with pytest.raises(ValidationError):
        project(title="  ")

def test_defaults():
    n = node("n1")
    assert n.effort is Effort.MEDIUM and n.timing == TimingNone() and n.completed is False and n.depends_on == []

def test_timing_variants_parse():
    assert Node.model_validate({"id": "n1", "title": "t", "timing": {"kind": "deadline", "date": "2027-03-01"}}).timing == TimingDeadline(kind="deadline", date=date(2027, 3, 1))
    assert Node.model_validate({"id": "n1", "title": "t", "timing": {"kind": "cadence", "text": "3× per week"}}).timing.text == "3× per week"

@pytest.mark.parametrize("timing", [{"kind": "deadline", "date": "2027-02-30"}, {"kind": "cadence", "text": ""}, {"kind": "weekly"}])
def test_invalid_timing_rejected(timing):
    with pytest.raises(ValidationError):
        Node.model_validate({"id": "n1", "title": "t", "timing": timing})

def test_unknown_field_rejected():
    with pytest.raises(ValidationError):
        Node.model_validate({"id": "n1", "title": "t", "colour": "red"})

def test_project_lookup_and_children():
    p = project(node("n1"), node("n2", "n1"), node("n3", "n1"))
    assert p.node("n2").parent_id == "n1"
    assert [n.id for n in p.children_of("n1")] == ["n2", "n3"]
    assert [n.id for n in p.children_of(None)] == ["n1"]

def test_project_lookup_unknown_raises_domain_error():
    with pytest.raises(DomainError) as e:
        project().node("n9")
    assert e.value.code is ErrorCode.UNKNOWN_NODE

def test_new_project():
    p = new_project("Run 10 km", NOW)
    assert p.title == "Run 10 km" and p.revision == 0 and p.next_node_seq == 1 and p.created_at == p.updated_at == NOW
```

(Add the missing imports: `date`, `DomainError`, `ErrorCode`, `new_project`, and a module constant `NOW = datetime(2026, 12, 17, tzinfo=UTC)`.)

- [ ] **Step 2: Run to verify failure**

Run: `uv run pytest tests/domain/test_model.py`
Expected: FAIL (ImportError: `planner.domain.model`).

- [ ] **Step 3: Implement `errors.py`, `model.py` and `tests/builders.py` per the Interfaces block.**

- [ ] **Step 4: Run tests**

Run: `uv run pytest tests/domain/test_model.py && uv run mypy src`
Expected: all pass, mypy clean.

- [ ] **Step 5: Commit**

```bash
git add src/planner/domain tests
git commit -m "feat(domain): project and node models with field validation"
```

---

### Task 3: Structural invariants (I1–I5)

**Files:**
- Create: `src/planner/domain/invariants.py`, `tests/domain/test_invariants.py`
- Modify: `docs/wiki/plan.md` (tick "Model: … invariants I1–I7")

**Interfaces:**
- Consumes: `Project`, `Node`, `DomainError`, `ErrorCode` (Task 2)
- Produces: `def check_invariants(project: Project) -> None`, which raises the first violation as `DomainError` with `op_index=None`.

Cycle detection: DFS per level over `depends_on`. Message names the nodes involved.

- [ ] **Step 1: Write the failing tests** (`tests/domain/test_invariants.py`, table-driven)

```python
@pytest.mark.parametrize("proj, code", [
    (project(node("n1"), node("n1")), ErrorCode.DUPLICATE_ID),                                   # I1
    (project(node("n1"), node("n5"), next_node_seq=5), ErrorCode.ID_SEQUENCE),                   # I1
    (project(node("n2", "n9")), ErrorCode.UNKNOWN_NODE),                                         # I2
    (project(node("n1"), node("n2", "n1"), node("n3", "n2")), ErrorCode.DEPTH_EXCEEDED),         # I2
    (project(node("n1"), node("n2", deps=["n9"])), ErrorCode.UNKNOWN_NODE),                      # I3
    (project(node("n1"), node("n2", "n1"), node("n3", deps=["n2"])), ErrorCode.NOT_SIBLING),     # I3
    (project(node("n1", deps=["n1"])), ErrorCode.SELF_DEPENDENCY),                               # I3
    (project(node("n1"), node("n2", deps=["n1", "n1"])), ErrorCode.DUPLICATE_DEPENDENCY),        # I3
    (project(node("n1", deps=["n3"]), node("n2", deps=["n1"]), node("n3", deps=["n2"])), ErrorCode.CYCLE),  # I4
    (project(node("n1", completed=True), node("n2", "n1")), ErrorCode.COMPOSITE_COMPLETED),     # I5
])
def test_invariant_violation(proj, code):
    with pytest.raises(DomainError) as e:
        check_invariants(proj)
    assert e.value.code is code and e.value.op_index is None

def test_valid_two_level_project_passes():
    check_invariants(project(
        node("n1", completed=True), node("n2", deps=["n1"]),
        node("n3", "n2"), node("n4", "n2", deps=["n3"]), node("n5", deps=["n2"]),
    ))

def test_cycle_inside_composite_detected():
    with pytest.raises(DomainError) as e:
        check_invariants(project(node("n1"), node("n2", "n1", deps=["n3"]), node("n3", "n1", deps=["n2"])))
    assert e.value.code is ErrorCode.CYCLE
```

Note: the `project()` builder must not call `check_invariants` itself, so these invalid projects can be built.

- [ ] **Step 2: Run to verify failure.** Run: `uv run pytest tests/domain/test_invariants.py`. Expected: FAIL (ImportError).
- [ ] **Step 3: Implement `check_invariants`.**
- [ ] **Step 4: Run.** Run: `uv run pytest tests/domain && uv run mypy src`. Expected: all pass.
- [ ] **Step 5: Tick the model task in `docs/wiki/plan.md`, then commit**

```bash
git add src/planner/domain/invariants.py tests/domain/test_invariants.py docs/wiki/plan.md
git commit -m "feat(domain): structural invariants I1-I5"
```

---

### Task 4: Derived values: kind, completion, status, progress

**Files:**
- Create: `src/planner/domain/derived.py`, `tests/domain/test_derived.py`

**Interfaces:**
- Consumes: `Project`, `Node`, `Effort` (Task 2)
- Produces:
  - `class NodeKind(StrEnum)`: `ACTIVITY="activity"`, `COMPOSITE="composite"`
  - `class Status(StrEnum)`: `READY="ready"`, `WAITING="waiting"`, `COMPLETED="completed"`
  - `class Progress(BaseModel, frozen=True)`: `done: int`, `total: int`, `percent: int`
  - `EFFORT_WEIGHT: Mapping[Effort, int] = {LOW: 1, MEDIUM: 2, HIGH: 3}`
  - `def kind(project: Project, node_id: str) -> NodeKind`
  - `def is_complete(project: Project, node_id: str) -> bool`
  - `def status(project: Project, node_id: str) -> Status`
  - `def progress(project: Project, root: str | None = None) -> Progress`: `root=None` covers the whole project, otherwise the subtree under that composite (or the single activity itself)

Percent rounds half up: `int(100 * done_w / total_w + 0.5)`; 0 when there are no leaves.

- [ ] **Step 1: Write the failing tests**

```python
def test_kind():
    p = project(node("n1"), node("n2", "n1"), node("n3"))
    assert kind(p, "n1") is NodeKind.COMPOSITE and kind(p, "n2") is NodeKind.ACTIVITY and kind(p, "n3") is NodeKind.ACTIVITY

def test_composite_complete_only_when_all_children_complete():
    p = project(node("n1"), node("n2", "n1", completed=True), node("n3", "n1"))
    assert not is_complete(p, "n1")
    p2 = project(node("n1"), node("n2", "n1", completed=True), node("n3", "n1", completed=True))
    assert is_complete(p2, "n1")

def test_status_ready_waiting_completed():
    p = project(node("n1", completed=True), node("n2", deps=["n1"]), node("n3", deps=["n2"]))
    assert [status(p, i) for i in ("n1", "n2", "n3")] == [Status.COMPLETED, Status.READY, Status.WAITING]

def test_child_of_waiting_composite_is_waiting_even_without_own_deps():
    p = project(node("n1"), node("n2", deps=["n1"]), node("n3", "n2"))
    assert status(p, "n3") is Status.WAITING

def test_child_ready_when_parent_predecessors_complete_and_own_deps_complete():
    p = project(node("n1", completed=True), node("n2", deps=["n1"]), node("n3", "n2", completed=True), node("n4", "n2", deps=["n3"]))
    assert status(p, "n4") is Status.READY

def test_dependency_on_composite_uses_derived_completion():
    p = project(node("n1"), node("n2", "n1", completed=True), node("n3", deps=["n1"]))
    assert status(p, "n3") is Status.READY

def test_progress_spec_example_fraction_counts_leaves():
    # A done (low), B composite with 10 activities 1 done, C open (medium) -> 2/12
    kids = [node(f"n{i}", "n2", completed=(i == 3)) for i in range(3, 13)]
    p = project(node("n1", completed=True, effort="low"), node("n2"), *kids, node("n13", effort="medium"))
    pr = progress(p)
    assert (pr.done, pr.total) == (2, 12)

def test_percent_weighted_by_effort_rounds_half_up():
    p = project(node("n1", completed=True, effort="low"), node("n2", effort="high"), node("n3", effort="high"), node("n4", effort="low"))
    assert progress(p).percent == 13   # 1/8 = 12.5 %

def test_progress_of_composite_subtree():
    p = project(node("n1"), node("n2", "n1", completed=True, effort="high"), node("n3", "n1", effort="low"), node("n4"))
    assert progress(p, "n1") == Progress(done=1, total=2, percent=75)

def test_empty_project_progress():
    assert progress(project()) == Progress(done=0, total=0, percent=0)
```

- [ ] **Step 2: Run to verify failure.** Run: `uv run pytest tests/domain/test_derived.py`. Expected: FAIL (ImportError).
- [ ] **Step 3: Implement `derived.py`.**
- [ ] **Step 4: Run.** Run: `uv run pytest tests/domain && uv run mypy src`. Expected: all pass.
- [ ] **Step 5: Commit**

```bash
git add src/planner/domain/derived.py tests/domain/test_derived.py
git commit -m "feat(domain): kind, completion, status and effort-weighted progress"
```

---

### Task 5: Change sets: parsing, atomic application, node and project edits

**Files:**
- Create: `src/planner/domain/operations.py`, `tests/domain/test_operations.py`

**Interfaces:**
- Consumes: `Project`, `NewNode`, `Node`, `Effort`, `Timing`, `Title`, `DomainError`, `ErrorCode` (Task 2); `check_invariants` (Task 3); `kind` (Task 4)
- Produces:
  - `class Origin(StrEnum)`: `USER="user"`, `LLM="llm"`
  - `NodeChanges(BaseModel)`: all optional: `title: Title`, `description`, `done_when`, `relevance`, `effort`, `timing` (only fields explicitly set apply: use `model_fields_set`)
  - `ProjectChanges(BaseModel)`: optional `title: Title`, `goal`, `context`
  - Operation models (frozen, `extra="forbid"`): `AddNode(op: Literal["add_node"], node: NewNode)`, `UpdateNode(op: Literal["update_node"], id: NodeId, changes: NodeChanges)`, `MoveNode(op: Literal["move_node"], id: NodeId, parent_id: NodeId | None)`, `DeleteNode(op: Literal["delete_node"], id: NodeId)`, `AddDependency(op: Literal["add_dependency"], id: NodeId, depends_on: NodeId)`, `RemoveDependency(op: Literal["remove_dependency"], id: NodeId, depends_on: NodeId)`, `UpdateProject(op: Literal["update_project"], changes: ProjectChanges)`, `SetCompleted(op: Literal["set_completed"], id: NodeId, completed: bool)`
  - `Operation = Annotated[AddNode | UpdateNode | MoveNode | DeleteNode | AddDependency | RemoveDependency | UpdateProject | SetCompleted, Field(discriminator="op")]`
  - `LLM_OPERATIONS`: tuple of the operation classes minus `SetCompleted` (Phase 4 builds the `respond` schema from it)
  - `def parse_operations(raw: Sequence[Mapping[str, Any]]) -> list[Operation]`: raises `DomainError(INVALID_VALUE, op_index=i)` on the first invalid item
  - `def apply_change_set(project: Project, operations: Sequence[Operation], origin: Origin) -> Project`

`apply_change_set` works on a mutable working copy (e.g. a `dict[str, Node]` in order plus `next_node_seq`), applies each op in order, wraps any error raised by op `i` (including a pydantic `ValidationError` from rebuilding a node) as a `DomainError` with `op_index=i`, then builds the new `Project` and runs `check_invariants` (errors keep `op_index=None`). Ops implemented here: `add_node` (with promotion), `update_node`, `update_project`, `set_completed`, `add_dependency`, `remove_dependency`. `move_node`/`delete_node` raise `NotImplementedError` until Task 6. Rebuild nodes with `Node.model_validate({**old.model_dump(), **changes})` so values are re-validated (`model_copy(update=…)` does not validate).

- [ ] **Step 1: Write the failing tests**

```python
def add(id, parent=None, **kw):
    return AddNode(op="add_node", node=NewNode(id=id, parent_id=parent, title=kw.pop("title", f"T {id}"), **kw))

def test_add_node_assigns_and_bumps_sequence():
    p = apply_change_set(project(node("n1")), [add("n2"), add("n3")], Origin.LLM)
    assert [n.id for n in p.nodes] == ["n1", "n2", "n3"] and p.next_node_seq == 4

def test_add_node_reusing_deleted_id_rejected():
    p = project(node("n1"), next_node_seq=9)
    with pytest.raises(DomainError) as e:
        apply_change_set(p, [add("n3")], Origin.LLM)
    assert e.value.code is ErrorCode.ID_SEQUENCE and e.value.op_index == 0

def test_later_op_can_reference_node_added_earlier_in_same_set():
    p = apply_change_set(project(node("n1")), [add("n2"), AddDependency(op="add_dependency", id="n2", depends_on="n1")], Origin.LLM)
    assert p.node("n2").depends_on == ["n1"]

def test_adding_child_promotes_completed_activity_and_resets_completion():
    p = apply_change_set(project(node("n1", completed=True)), [add("n2", "n1")], Origin.LLM)
    assert p.node("n1").completed is False

def test_update_node_changes_only_given_fields_and_keeps_completion():
    p0 = project(node("n1", completed=True, description="old", effort="low"))
    p = apply_change_set(p0, [UpdateNode(op="update_node", id="n1", changes=NodeChanges(description="new"))], Origin.LLM)
    n = p.node("n1")
    assert (n.description, n.effort, n.completed) == ("new", Effort.LOW, True)

def test_update_project_fields():
    p = apply_change_set(project(), [UpdateProject(op="update_project", changes=ProjectChanges(context="Beginner"))], Origin.LLM)
    assert p.context == "Beginner"

def test_set_completed_forbidden_for_llm():
    with pytest.raises(DomainError) as e:
        apply_change_set(project(node("n1")), [SetCompleted(op="set_completed", id="n1", completed=True)], Origin.LLM)
    assert e.value.code is ErrorCode.FORBIDDEN_ORIGIN and e.value.op_index == 0

def test_set_completed_on_composite_rejected():
    with pytest.raises(DomainError) as e:
        apply_change_set(project(node("n1"), node("n2", "n1")), [SetCompleted(op="set_completed", id="n1", completed=True)], Origin.USER)
    assert e.value.code is ErrorCode.NOT_ACTIVITY

def test_set_completed_by_user():
    assert apply_change_set(project(node("n1")), [SetCompleted(op="set_completed", id="n1", completed=True)], Origin.USER).node("n1").completed

def test_add_dependency_creating_cycle_rejected_whole_set():
    p0 = project(node("n1"), node("n2", deps=["n1"]))
    with pytest.raises(DomainError) as e:
        apply_change_set(p0, [add("n3"), AddDependency(op="add_dependency", id="n1", depends_on="n2")], Origin.LLM)
    assert e.value.code is ErrorCode.CYCLE

def test_remove_absent_dependency_rejected():
    with pytest.raises(DomainError) as e:
        apply_change_set(project(node("n1"), node("n2")), [RemoveDependency(op="remove_dependency", id="n2", depends_on="n1")], Origin.USER)
    assert e.value.code is ErrorCode.DEPENDENCY_ABSENT

def test_failed_change_set_leaves_input_untouched():
    p0 = project(node("n1"), node("n2"))
    before = p0.model_dump()
    ops = [add("n3"), UpdateNode(op="update_node", id="n1", changes=NodeChanges(title="X")), UpdateNode(op="update_node", id="n9", changes=NodeChanges(title="Y"))]
    with pytest.raises(DomainError) as e:
        apply_change_set(p0, ops, Origin.LLM)
    assert e.value.op_index == 2 and p0.model_dump() == before

@pytest.mark.parametrize("raw", [
    {"op": "update_node", "id": "n1", "changes": {"timing": {"kind": "deadline", "date": "2027-02-30"}}},
    {"op": "update_node", "id": "n1", "changes": {"timing": {"kind": "cadence", "text": ""}}},
    {"op": "update_node", "id": "n1", "changes": {"effort": "huge"}},
    {"op": "explode"},
])
def test_parse_operations_invalid_value_is_domain_error(raw):
    with pytest.raises(DomainError) as e:
        parse_operations([{"op": "delete_node", "id": "n1"}, raw])
    assert e.value.code is ErrorCode.INVALID_VALUE and e.value.op_index == 1

def test_parse_operations_roundtrip():
    ops = parse_operations([{"op": "add_dependency", "id": "n2", "depends_on": "n1"}])
    assert ops == [AddDependency(op="add_dependency", id="n2", depends_on="n1")]
```

- [ ] **Step 2: Run to verify failure.** Run: `uv run pytest tests/domain/test_operations.py`. Expected: FAIL (ImportError).
- [ ] **Step 3: Implement `operations.py` per the Interfaces block.**
- [ ] **Step 4: Run.** Run: `uv run pytest tests/domain && uv run mypy src`. Expected: all pass.
- [ ] **Step 5: Commit**

```bash
git add src/planner/domain/operations.py tests/domain/test_operations.py
git commit -m "feat(domain): atomic change sets with node, dependency and project operations"
```

---

### Task 6: Structural operations: move and delete

**Files:**
- Modify: `src/planner/domain/operations.py`
- Create: `tests/domain/test_operations_structure.py`
- Modify: `docs/wiki/plan.md` (tick "Operations and `apply_change_set` …")

**Interfaces:**
- Consumes: everything from Task 5.
- Produces: `move_node` and `delete_node` handled by `apply_change_set`.

Rules (spec `03-domain-model.md` § Operations):
- `move_node`: reject with `DEPTH_EXCEEDED` if the node has children and the target is not `None`, or if the target has a parent (would make a third level). Reject `UNKNOWN_NODE` if the target does not exist. Reject `DEPTH_EXCEEDED` if the target is the node itself. Remove dependencies between the node and its former siblings in both directions. Promote the target (reset `completed`). If the former parent is left childless, set its `completed=False`. Keep the moved node's `completed`.
- `delete_node`: remove the node and its children and drop them from every `depends_on`. If the former parent is left childless, set its `completed=False`.

- [ ] **Step 1: Write the failing tests**

```python
def move(id, parent): return MoveNode(op="move_node", id=id, parent_id=parent)
def delete(id): return DeleteNode(op="delete_node", id=id)

def test_move_removes_dependencies_with_former_siblings_both_directions():
    p0 = project(node("n1"), node("n2", deps=["n1"]), node("n3", deps=["n2"]), node("n4"))
    p = apply_change_set(p0, [move("n2", "n4")], Origin.LLM)
    assert p.node("n2").parent_id == "n4" and p.node("n2").depends_on == [] and p.node("n3").depends_on == []

def test_move_preserves_completion_and_promotes_target():
    p0 = project(node("n1", completed=True), node("n2", completed=True))
    p = apply_change_set(p0, [move("n1", "n2")], Origin.LLM)
    assert p.node("n1").completed is True and p.node("n2").completed is False

def test_move_to_top_level_and_former_parent_demoted():
    p0 = project(node("n1"), node("n2", "n1", completed=True))
    p = apply_change_set(p0, [move("n2", None)], Origin.LLM)
    assert p.node("n2").parent_id is None and kind(p, "n1") is NodeKind.ACTIVITY and p.node("n1").completed is False

```

```python
def test_move_composite_under_node_rejected():
    p0 = project(node("n1"), node("n2", "n1"), node("n3"))
    with pytest.raises(DomainError) as e:
        apply_change_set(p0, [move("n1", "n3")], Origin.LLM)
    assert e.value.code is ErrorCode.DEPTH_EXCEEDED

def test_move_under_inner_node_rejected():
    p0 = project(node("n1"), node("n2", "n1"), node("n3"))
    with pytest.raises(DomainError) as e:
        apply_change_set(p0, [move("n3", "n2")], Origin.LLM)
    assert e.value.code is ErrorCode.DEPTH_EXCEEDED

def test_move_under_itself_rejected():
    with pytest.raises(DomainError) as e:
        apply_change_set(project(node("n1")), [move("n1", "n1")], Origin.LLM)
    assert e.value.code is ErrorCode.DEPTH_EXCEEDED

def test_move_to_unknown_parent_rejected():
    with pytest.raises(DomainError) as e:
        apply_change_set(project(node("n1")), [move("n1", "n7")], Origin.LLM)
    assert e.value.code is ErrorCode.UNKNOWN_NODE

def test_delete_composite_cascades_and_cleans_dependencies():
    p0 = project(node("n1"), node("n2", "n1"), node("n3", "n1"), node("n4", deps=["n1"]))
    p = apply_change_set(p0, [delete("n1")], Origin.LLM)
    assert [n.id for n in p.nodes] == ["n4"] and p.node("n4").depends_on == [] and p.next_node_seq == p0.next_node_seq

def test_delete_last_child_demotes_parent():
    p = apply_change_set(project(node("n1"), node("n2", "n1", completed=True)), [delete("n2")], Origin.USER)
    assert kind(p, "n1") is NodeKind.ACTIVITY and p.node("n1").completed is False

def test_untouched_nodes_keep_completion_after_restructuring():
    p0 = project(node("n1", completed=True), node("n2", completed=True), node("n3"), node("n4", "n3", completed=True))
    p = apply_change_set(p0, [delete("n2"), add("n9", "n3"), move("n1", "n3")], Origin.LLM)  # add() from test_operations
    assert p.node("n4").completed is True and p.node("n1").completed is True
```

Import `add` from `tests/domain/test_operations.py` or move `add()` into `tests/builders.py` (preferred; update Task 5's tests to import it from there). `n9` requires `next_node_seq ≤ 9`, which holds by default.

- [ ] **Step 2: Run to verify failure.** Run: `uv run pytest tests/domain/test_operations_structure.py`. Expected: FAIL (`NotImplementedError`).
- [ ] **Step 3: Implement `move_node` and `delete_node` in `operations.py`.**
- [ ] **Step 4: Run.** Run: `uv run pytest tests/domain && uv run mypy src`. Expected: all pass.
- [ ] **Step 5: Tick the operations task in `docs/wiki/plan.md`, then commit**

```bash
git add src/planner/domain/operations.py tests docs/wiki/plan.md
git commit -m "feat(domain): move and delete operations with promotion and demotion"
```

---

### Task 7: Change markers, public API and phase gate

**Files:**
- Modify: `src/planner/domain/derived.py`, `src/planner/domain/__init__.py`, `docs/wiki/plan.md`
- Create: `tests/domain/test_change_markers.py`

**Interfaces:**
- Consumes: `Project`, `Node` (Task 2)
- Produces:
  - `class ChangeMarker(StrEnum)`: `ADDED="added"`, `MODIFIED="modified"`, `DELETED="deleted"`
  - `def change_markers(draft: Project, saved: Project | None) -> dict[str, ChangeMarker]`: only nodes that have a marker appear; `saved=None` → `{}`; `MODIFIED` compares `model_dump(exclude={"completed"})`; `DELETED` omits nodes whose parent is also deleted
  - `planner.domain.__init__` re-exports: `Project, Node, NewNode, Effort, Timing, TimingNone, TimingDeadline, TimingCadence, ChatMessage, Role, new_project, DomainError, ErrorCode, check_invariants, Origin, Operation, LLM_OPERATIONS, parse_operations, apply_change_set, NodeKind, Status, Progress, ChangeMarker, kind, is_complete, status, progress, change_markers`

- [ ] **Step 1: Write the failing tests**

```python
def test_never_saved_project_has_no_markers():
    assert change_markers(project(node("n1")), None) == {}

def test_added_modified_deleted():
    saved = project(node("n1"), node("n2"), node("n3"))
    draft = project(node("n1", description="changed"), node("n3"), node("n4"))
    assert change_markers(draft, saved) == {"n1": ChangeMarker.MODIFIED, "n2": ChangeMarker.DELETED, "n4": ChangeMarker.ADDED}

def test_completion_change_is_not_a_modification():
    assert change_markers(project(node("n1", completed=True)), project(node("n1"))) == {}

def test_moved_node_is_modified():
    saved = project(node("n1"), node("n2"))
    assert change_markers(project(node("n1"), node("n2", "n1")), saved) == {"n2": ChangeMarker.MODIFIED}

def test_deleted_children_of_deleted_parent_are_not_listed():
    saved = project(node("n1"), node("n2", "n1"), node("n3"))
    assert change_markers(project(node("n3")), saved) == {"n1": ChangeMarker.DELETED}

def test_public_api_exports():
    import planner.domain as d
    for name in ("Project", "apply_change_set", "parse_operations", "progress", "status", "change_markers", "LLM_OPERATIONS"):
        assert hasattr(d, name)
```

- [ ] **Step 2: Run to verify failure.** Run: `uv run pytest tests/domain/test_change_markers.py`. Expected: FAIL (ImportError).
- [ ] **Step 3: Implement `change_markers` and the re-exports.**
- [ ] **Step 4: Phase gate**

Run: `uv run pytest --cov=planner.domain --cov-report=term-missing --cov-fail-under=95 && uv run ruff check && uv run ruff format --check && uv run mypy src`
Expected: all pass, coverage ≥ 95 %, no lint or type errors. Also run `grep -rnE "^(from|import) (os|pathlib|io|json|fastapi|langchain|planner\.(application|adapters))" src/planner/domain` and expect no output (domain purity).

- [ ] **Step 5: Wiki and plan**

Tick "Derived values: …" in `docs/wiki/plan.md`. If any implementation detail differs from `03-domain-model.md` (e.g. error codes, rounding), update the page in the same commit; add the error code list to `03-domain-model.md` § Operations.

- [ ] **Step 6: Commit**

```bash
git add src/planner/domain tests docs/wiki
git commit -m "feat(domain): change markers and public domain API"
```
