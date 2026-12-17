# Phase 2 – Storage and Configuration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist projects as JSON files with an index cache and trash, resolve settings from CLI > env > file > default, and provide the `planner` command-line entry point.

**Architecture:** Adapters behind application ports (ADR-0003). `JsonProjectRepository` implements `ProjectRepository`; `JsonSettingsStore` implements `SettingsStore`; settings resolution is a pure function. The CLI parses flags into overrides; starting the web server and opening the browser move to phase 3, where the server exists.

**Tech Stack:** Python 3.14 stdlib (`json`, `os`, `pathlib`, `argparse`, `tempfile`), Pydantic v2, pytest with `tmp_path` and `monkeypatch`.

**Spec:** `docs/wiki/10-storage-and-configuration.md` (primary), `docs/wiki/05-architecture.md` § Ports, `docs/wiki/06-non-functional-requirements.md` (N3–N6), `docs/wiki/04-use-cases.md` (UC2 AC4, UC11, UC14), `docs/wiki/adr/0006-configuration-and-secrets.md`, `docs/wiki/adr/0007-files-as-source-of-truth.md`.

## Global Constraints

- No new runtime dependency.
- Every write: temp file in the same folder → flush + `fsync` → `os.replace` (N5). Settings file mode `600` (N4).
- Never delete user files: trashed projects move to `<projects_dir>/.trash/` (N5, UC11).
- Every JSON file carries `schema_version` (currently `1`); a newer version is refused with a clear message (N6).
- Project file key order: `schema_version, id, title, goal, context, next_node_seq, revision, created_at, updated_at, nodes, chat`; 2-space indent; UTF-8, `ensure_ascii=False`.
- A loaded project must pass `check_invariants`; otherwise it is *unreadable* and the file is left untouched (closes phase 1 deferred minor).
- API keys never logged or printed in full; masked form `sk-…a3f` (first 3 + `…` + last 3; keys shorter than 10 chars → `…`).
- Precedence CLI > env > file > default; CLI/env values never written to the settings file.
- Names from the ubiquitous language. Commit trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. One branch per task, rebase onto main, ff-merge.

## Review Focus

- Stray files in the projects folder (`.DS_Store`, `notes.json`, a leftover `x.json.tmp` from a crash) are ignored, never listed and never touched → test in Task 3.
- A hand-edited project file that parses but breaks an invariant (a cycle) is listed as unreadable, `get` raises `UnreadableProject`, and its bytes are unchanged → test in Task 2.
- A corrupt settings file raises `SettingsFileError` with the path, and `load()` never rewrites it → test in Task 5.
- `~` in a projects folder given by CLI, env or file is expanded → test in Task 4.
- An index that lists a project whose file was deleted by hand is rebuilt and the project disappears from the home → test in Task 3.

---

## File structure

```
src/planner/adapters/__init__.py
src/planner/adapters/atomic.py                    # write_atomic
src/planner/application/__init__.py
src/planner/application/ports.py                  # ProjectSummary, errors, ProjectRepository, SettingsStore
src/planner/application/settings.py               # Provider, Settings, CliOverrides, Sourced, ResolvedSettings, resolve_settings, mask_key
src/planner/adapters/storage_json/__init__.py     # re-exports JsonProjectRepository
src/planner/adapters/storage_json/codec.py        # dump_project, load_project
src/planner/adapters/storage_json/repository.py   # JsonProjectRepository (files, revision, trash, index)
src/planner/adapters/config/__init__.py
src/planner/adapters/config/store.py              # default_settings_path, JsonSettingsStore
src/planner/cli.py                                # build_parser, main
tests/adapters/test_atomic_codec.py
tests/adapters/test_repository.py
tests/adapters/test_index.py
tests/application/test_settings_resolution.py
tests/adapters/test_settings_store.py
tests/test_cli.py
```

---

### Task 1: Atomic write and project codec

**Files:** Create `src/planner/adapters/{__init__,atomic}.py`, `src/planner/adapters/storage_json/{__init__,codec}.py`, `tests/adapters/__init__.py`, `tests/adapters/test_atomic_codec.py`.

**Interfaces:**
- Produces:
  - `write_atomic(path: Path, text: str, mode: int | None = None) -> None`: temp file in `path.parent` (`tempfile.NamedTemporaryFile(dir=…, delete=False, suffix=".tmp")`), write, flush, `os.fsync`, `os.chmod` if `mode`, `os.replace`; on any error the temp file is removed and the target is untouched.
  - `SCHEMA_VERSION = 1`
  - `class UnsupportedSchema(Exception)` (message names found and supported versions)
  - `dump_project(project: Project) -> str` (key order and format from Global Constraints, trailing newline)
  - `load_project(text: str) -> Project`: raises `ValueError` for invalid JSON or a missing `schema_version`, `UnsupportedSchema` if it is above `SCHEMA_VERSION`, `pydantic.ValidationError`, or `DomainError` from `check_invariants`

- [ ] **Step 1: Write the failing tests**

```python
def test_write_atomic_replaces_content_and_leaves_no_temp(tmp_path):
    f = tmp_path / "a.json"; f.write_text("old")
    write_atomic(f, "new")
    assert f.read_text() == "new" and [p.name for p in tmp_path.iterdir()] == ["a.json"]

def test_write_atomic_sets_mode(tmp_path):
    f = tmp_path / "s.json"; write_atomic(f, "{}", mode=0o600)
    assert stat.S_IMODE(f.stat().st_mode) == 0o600

def test_write_atomic_failure_keeps_old_file(tmp_path, monkeypatch):
    f = tmp_path / "a.json"; f.write_text("old")
    monkeypatch.setattr(os, "replace", lambda *a: (_ for _ in ()).throw(OSError("disk full")))
    with pytest.raises(OSError): write_atomic(f, "new")
    assert f.read_text() == "old" and [p.name for p in tmp_path.iterdir()] == ["a.json"]

def test_dump_key_order_and_roundtrip():
    p = project(node("n1", completed=True), node("n2", deps=["n1"], timing={"kind": "cadence", "text": "3× per week"}))
    text = dump_project(p)
    assert list(json.loads(text)) == ["schema_version", "id", "title", "goal", "context", "next_node_seq", "revision", "created_at", "updated_at", "nodes", "chat"]
    assert "3× per week" in text and load_project(text) == p

def test_load_rejects_newer_schema():
    data = json.loads(dump_project(project())); data["schema_version"] = 2
    with pytest.raises(UnsupportedSchema): load_project(json.dumps(data))

def test_load_rejects_missing_schema_version_and_bad_json():
    with pytest.raises(ValueError): load_project("{}")
    with pytest.raises(ValueError): load_project("{not json")

def test_load_runs_invariants():
    data = json.loads(dump_project(project(node("n1"), node("n2"))))
    data["nodes"][0]["depends_on"] = ["n2"]; data["nodes"][1]["depends_on"] = ["n1"]
    with pytest.raises(DomainError): load_project(json.dumps(data))
```

- [ ] **Step 2: Run to verify failure.** `uv run pytest tests/adapters/test_atomic_codec.py` → FAIL (ImportError).
- [ ] **Step 3: Implement** per Interfaces.
- [ ] **Step 4: Run.** `uv run pytest && uv run mypy src` → all pass.
- [ ] **Step 5: Commit** `feat(storage): atomic writes and versioned project codec`.

---

### Task 2: Application ports and JSON project repository (files, revision, trash)

**Files:** Create `src/planner/application/{__init__,ports}.py`, `src/planner/adapters/storage_json/repository.py`, `tests/adapters/test_repository.py`; Modify `src/planner/adapters/storage_json/__init__.py` (re-export).

**Interfaces:**
- Consumes: `write_atomic`, `dump_project`, `load_project`, `UnsupportedSchema` (Task 1); `Project`, `Progress` (domain).
- Produces (`application/ports.py`):
  - `class ProjectSummary(BaseModel, frozen)`: `id: UUID`, `title: str`, `goal_excerpt: str = ""`, `updated_at: datetime | None = None`, `revision: int = 0`, `progress: Progress = Progress(done=0,total=0,percent=0)`, `ready_count: int = 0`, `readable: bool = True`, `error: str | None = None`
  - `class RevisionConflict(Exception)`: attributes `expected: int`, `actual: int`
  - `class ProjectNotFound(Exception)`, `class UnreadableProject(Exception)`: attribute `reason: str`
  - `class ProjectRepository(Protocol)`: `list_summaries() -> list[ProjectSummary]`, `get(project_id: UUID) -> Project | None`, `save(project: Project, expected_revision: int | None) -> Project`, `trash(project_id: UUID) -> None`
- Produces (`repository.py`): `class JsonProjectRepository(root: Path)` implementing the protocol (`list_summaries` arrives in Task 3: raise `NotImplementedError` here).
  - `get`: `None` if `<root>/<id>.json` is missing; any load failure → `UnreadableProject(reason)`.
  - `save`: on-disk revision = revision in the file (0 if missing; if the file is unreadable, `UnreadableProject`). If `expected_revision is not None` and it differs → `RevisionConflict`. Writes the project with `revision = on_disk + 1` and returns it. Creates `root` if missing. Does not change `updated_at` (application concern).
  - `trash`: moves `<id>.json` to `<root>/.trash/<id>.json` (if taken, `<id>-<UTC yyyymmddThhmmss>.json`) with `os.replace`; missing → `ProjectNotFound`.

- [ ] **Step 1: Write the failing tests**

```python
def test_save_new_then_get(tmp_path):
    repo = JsonProjectRepository(tmp_path / "p")
    saved = repo.save(project(node("n1")), expected_revision=0)
    assert saved.revision == 1 and repo.get(saved.id) == saved

def test_get_missing_returns_none(tmp_path):
    assert JsonProjectRepository(tmp_path).get(uuid4()) is None

def test_save_with_stale_revision_conflicts(tmp_path):
    repo = JsonProjectRepository(tmp_path); p = repo.save(project(), 0)
    repo.save(p, 1)
    with pytest.raises(RevisionConflict) as e: repo.save(p, 1)
    assert (e.value.expected, e.value.actual) == (1, 2)

def test_forced_save_overwrites_and_bumps_past_disk(tmp_path):
    repo = JsonProjectRepository(tmp_path); p = repo.save(project(), 0); repo.save(p, 1)
    assert repo.save(p, expected_revision=None).revision == 3

def test_unreadable_file_is_reported_and_untouched(tmp_path):
    repo = JsonProjectRepository(tmp_path); p = repo.save(project(node("n1"), node("n2")), 0)
    f = tmp_path / f"{p.id}.json"; data = json.loads(f.read_text())
    data["nodes"][0]["depends_on"] = ["n2"]; data["nodes"][1]["depends_on"] = ["n1"]
    f.write_text(json.dumps(data)); before = f.read_bytes()
    with pytest.raises(UnreadableProject): repo.get(p.id)
    with pytest.raises(UnreadableProject): repo.save(p, 1)
    assert f.read_bytes() == before

def test_trash_moves_file(tmp_path):
    repo = JsonProjectRepository(tmp_path); p = repo.save(project(), 0)
    repo.trash(p.id)
    assert repo.get(p.id) is None and (tmp_path / ".trash" / f"{p.id}.json").exists()

def test_trash_twice_keeps_both_copies(tmp_path):
    repo = JsonProjectRepository(tmp_path); p = repo.save(project(), 0); repo.trash(p.id)
    repo.save(p.model_copy(update={"revision": 0}), 0); repo.trash(p.id)
    assert len(list((tmp_path / ".trash").iterdir())) == 2

def test_trash_missing_raises(tmp_path):
    with pytest.raises(ProjectNotFound): JsonProjectRepository(tmp_path).trash(uuid4())
```

- [ ] **Step 2–4:** fail (ImportError) → implement → `uv run pytest && uv run mypy src` pass.
- [ ] **Step 5: Tick "JSON project repository…" in `docs/wiki/plan.md`; commit** `feat(storage): JSON project repository with revision check and trash`.

---

### Task 3: Index cache

**Files:** Modify `src/planner/adapters/storage_json/repository.py`; Create `tests/adapters/test_index.py`.

**Interfaces:**
- Consumes: Task 2 repository; `progress`, `status`, `kind`, `NodeKind`, `Status` (domain).
- Produces: `JsonProjectRepository.list_summaries()`; the index is updated after `save` and `trash`.

Index file `<root>/index.json`: `{"schema_version": 1, "projects": [entry…]}`, where an entry is `ProjectSummary` fields plus `mtime_ns: int`. Project files are `<root>/<name>.json` whose stem parses as a UUID; nothing else is a project. The index is **stale** when it is missing, unparsable, has another `schema_version`, or when its `{id: mtime_ns}` differs from the stat of the project files present; then it is rebuilt by reading every project file (unreadable → `readable=False`, `title` = file name, `error` = reason) and rewritten atomically. `goal_excerpt` = first 160 characters of `goal`; `ready_count` = activities with status `READY`. Sort: readable first by `updated_at` desc, then unreadable by title.

Ruling vs spec: freshness compares file `mtime_ns`, not `revision`, so checking freshness needs `stat` only, not reading every file; the wiki page 10 and ADR-0007 are updated in this task.

- [ ] **Step 1: Write the failing tests**

```python
def test_summaries_sorted_newest_first_with_progress(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    old = repo.save(project(updated_at=T0), 0)
    new = repo.save(project(node("n1", completed=True), node("n2", deps=["n1"]), id=uuid4(), updated_at=T0 + timedelta(days=1), goal="x" * 300), 0)
    s = repo.list_summaries()
    assert [x.id for x in s] == [new.id, old.id]
    assert s[0].progress == Progress(done=1, total=2, percent=50) and s[0].ready_count == 1 and len(s[0].goal_excerpt) == 160

def test_index_written_and_reused(tmp_path, monkeypatch):
    repo = JsonProjectRepository(tmp_path); repo.save(project(), 0); repo.list_summaries()
    assert (tmp_path / "index.json").exists()
    monkeypatch.setattr("planner.adapters.storage_json.repository.load_project", lambda t: pytest.fail("rebuilt"))
    assert len(repo.list_summaries()) == 1

def test_corrupt_index_is_rebuilt(tmp_path):
    repo = JsonProjectRepository(tmp_path); repo.save(project(), 0)
    (tmp_path / "index.json").write_text("{oops")
    assert len(repo.list_summaries()) == 1

def test_project_deleted_by_hand_disappears(tmp_path):
    repo = JsonProjectRepository(tmp_path); p = repo.save(project(), 0); repo.list_summaries()
    (tmp_path / f"{p.id}.json").unlink()
    assert repo.list_summaries() == []

def test_file_changed_elsewhere_refreshes_summary(tmp_path):
    repo = JsonProjectRepository(tmp_path); p = repo.save(project(), 0); repo.list_summaries()
    other = JsonProjectRepository(tmp_path)
    f = tmp_path / f"{p.id}.json"; data = json.loads(f.read_text()); data["title"] = "Renamed"
    f.write_text(json.dumps(data)); os.utime(f, ns=(1, 1))
    assert other.list_summaries()[0].title == "Renamed"

def test_stray_files_ignored(tmp_path):
    repo = JsonProjectRepository(tmp_path); repo.save(project(), 0)
    for name in (".DS_Store", "notes.json", f"{uuid4()}.json.tmp"): (tmp_path / name).write_text("x")
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.name != "index.json"}
    assert len(repo.list_summaries()) == 1
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.name != "index.json"} == before

def test_unreadable_project_listed_last(tmp_path):
    repo = JsonProjectRepository(tmp_path); repo.save(project(), 0)
    (tmp_path / f"{uuid4()}.json").write_text("{broken")
    s = repo.list_summaries()
    assert [x.readable for x in s] == [True, False] and s[1].error

def test_save_and_trash_update_index(tmp_path):
    repo = JsonProjectRepository(tmp_path); p = repo.save(project(title="A"), 0)
    repo.save(p.model_copy(update={"title": "B"}), 1)
    assert repo.list_summaries()[0].title == "B"
    repo.trash(p.id)
    assert repo.list_summaries() == []

def test_empty_or_missing_root(tmp_path):
    assert JsonProjectRepository(tmp_path / "nope").list_summaries() == []
```

- [ ] **Step 2–4:** fail (NotImplementedError) → implement → pass.
- [ ] **Step 5: Update `docs/wiki/10-storage-and-configuration.md` § Index (entry gains `mtime_ns`, `readable`, `error`; freshness rule) and append `Amended 2026-12-17: freshness uses file mtime_ns instead of revision (stat only).` to ADR-0007; tick "Index cache…"; commit** `feat(storage): self-healing index cache`.

---

### Task 4: Settings model, pure resolution and masking

**Files:** Create `src/planner/application/settings.py`, `tests/application/__init__.py`, `tests/application/test_settings_resolution.py`.

**Interfaces:**
- Produces:
  - `class Provider(StrEnum)`: `ANTHROPIC="anthropic"`, `OPENAI="openai"`, `GOOGLE="google"`, `XAI="xai"`, `LOCAL="local"`
  - `class Language(StrEnum)`: `EN="en"`, `IT="it"`
  - `class Source(StrEnum)`: `CLI="cli"`, `ENV="env"`, `FILE="file"`, `DEFAULT="default"`
  - `class LlmSettings(BaseModel)`: `provider: Provider | None = None`, `model: str | None = None`, `base_url: str | None = None`, `api_keys: dict[Provider, str | None] = {}`
  - `class Settings(BaseModel)` (the file contents): `schema_version: Literal[1] = 1`, `projects_dir: str | None = None`, `language: Language | None = None`, `llm: LlmSettings = LlmSettings()`
  - `class CliOverrides(BaseModel)`: optional `projects_dir`, `provider: Provider`, `model`, `api_key`, `base_url`, `language: Language`
  - `@dataclass(frozen=True) class Sourced[T]`: `value: T`, `source: Source`
  - `@dataclass(frozen=True) class ResolvedSettings`: `projects_dir: Sourced[Path | None]`, `language: Sourced[Language | None]`, `provider: Sourced[Provider | None]`, `model: Sourced[str | None]`, `base_url: Sourced[str | None]`, `api_keys: dict[Provider, Sourced[str | None]]`
  - `DEFAULT_MODELS: Mapping[Provider, str] = {Provider.ANTHROPIC: "claude-sonnet-5-5"}`
  - `ENV_API_KEYS: Mapping[Provider, str]` = `ANTHROPIC_API_KEY, OPENAI_API_KEY, GOOGLE_API_KEY, XAI_API_KEY, PLANNER_LOCAL_API_KEY`
  - `resolve_settings(file: Settings, env: Mapping[str, str], cli: CliOverrides) -> ResolvedSettings`: env names from wiki page 10 (`PLANNER_PROJECTS_DIR`, `PLANNER_PROVIDER`, `PLANNER_MODEL`, `PLANNER_BASE_URL`, `PLANNER_LANGUAGE`). `--api-key` applies to the **resolved** provider only. Model default comes from `DEFAULT_MODELS[provider]`. `projects_dir` goes through `Path(value).expanduser()`. Empty env strings count as unset. Invalid env values for provider or language raise `ValueError` naming the variable.
  - `mask_key(key: str | None) -> str | None`

- [ ] **Step 1: Write the failing tests**

```python
def test_precedence_cli_over_env_over_file():
    file = Settings(llm=LlmSettings(provider="openai", model="f"))
    r = resolve_settings(file, {"PLANNER_MODEL": "e"}, CliOverrides(model="c"))
    assert r.model == Sourced("c", Source.CLI) and r.provider == Sourced(Provider.OPENAI, Source.FILE)
    assert resolve_settings(file, {"PLANNER_MODEL": "e"}, CliOverrides()).model == Sourced("e", Source.ENV)

def test_defaults():
    r = resolve_settings(Settings(), {}, CliOverrides())
    assert r.projects_dir == Sourced(None, Source.DEFAULT) and r.provider.value is None and r.model.value is None

def test_default_model_for_provider():
    r = resolve_settings(Settings(), {}, CliOverrides(provider="anthropic"))
    assert r.model == Sourced("claude-sonnet-5-5", Source.DEFAULT)

def test_api_key_flag_applies_to_resolved_provider_only():
    file = Settings(llm=LlmSettings(provider="xai", api_keys={"openai": "sk-file"}))
    r = resolve_settings(file, {"ANTHROPIC_API_KEY": "sk-env"}, CliOverrides(api_key="sk-cli"))
    assert r.api_keys[Provider.XAI] == Sourced("sk-cli", Source.CLI)
    assert r.api_keys[Provider.ANTHROPIC] == Sourced("sk-env", Source.ENV)
    assert r.api_keys[Provider.OPENAI] == Sourced("sk-file", Source.FILE)
    assert r.api_keys[Provider.GOOGLE] == Sourced(None, Source.DEFAULT)

@pytest.mark.parametrize("src", ["cli", "env", "file"])
def test_projects_dir_tilde_expanded(src, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    file = Settings(projects_dir="~/P") if src == "file" else Settings()
    env = {"PLANNER_PROJECTS_DIR": "~/P"} if src == "env" else {}
    cli = CliOverrides(projects_dir="~/P") if src == "cli" else CliOverrides()
    assert resolve_settings(file, env, cli).projects_dir.value == tmp_path / "P"

def test_empty_env_is_unset():
    assert resolve_settings(Settings(), {"PLANNER_MODEL": ""}, CliOverrides()).model.source is Source.DEFAULT

def test_invalid_env_provider_names_variable():
    with pytest.raises(ValueError, match="PLANNER_PROVIDER"):
        resolve_settings(Settings(), {"PLANNER_PROVIDER": "skynet"}, CliOverrides())

@pytest.mark.parametrize(("key", "masked"), [("sk-ant-api03-abcdefa3f", "sk-…a3f"), ("short", "…"), (None, None)])
def test_mask_key(key, masked):
    assert mask_key(key) == masked
```

- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5: Commit** `feat(config): settings model with CLI > env > file precedence and key masking`.

---

### Task 5: Settings file store

**Files:** Create `src/planner/adapters/config/{__init__,store}.py`, `tests/adapters/test_settings_store.py`.

**Interfaces:**
- Consumes: Task 4 types; `write_atomic` (Task 1).
- Produces:
  - `default_settings_path(env: Mapping[str, str]) -> Path`: `PLANNER_CONFIG` > `$XDG_CONFIG_HOME/planner/settings.json` > `~/.config/planner/settings.json`
  - `class SettingsFileError(Exception)` (message includes the path and the reason)
  - `class JsonSettingsStore(path: Path, env: Mapping[str, str], cli: CliOverrides)`: `read_file() -> Settings` (missing → `Settings()`; invalid JSON or schema → `SettingsFileError`); `load() -> ResolvedSettings`; `save(settings: Settings) -> None` (creates parent dirs, `write_atomic(..., mode=0o600)`, `indent=2`)
  - Add to `application/ports.py`: `class SettingsStore(Protocol)` with `load() -> ResolvedSettings` and `save(settings: Settings) -> None`

- [ ] **Step 1: Write the failing tests**

```python
def test_default_path_precedence(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert default_settings_path({}) == tmp_path / ".config/planner/settings.json"
    assert default_settings_path({"XDG_CONFIG_HOME": "/x"}) == Path("/x/planner/settings.json")
    assert default_settings_path({"PLANNER_CONFIG": "/y.json", "XDG_CONFIG_HOME": "/x"}) == Path("/y.json")

def test_missing_file_gives_defaults(tmp_path):
    assert JsonSettingsStore(tmp_path / "s.json", {}, CliOverrides()).load().projects_dir.value is None

def test_save_then_load_with_mode_600(tmp_path):
    path = tmp_path / "cfg" / "s.json"; store = JsonSettingsStore(path, {}, CliOverrides())
    store.save(Settings(projects_dir=str(tmp_path / "P"), llm=LlmSettings(provider="anthropic", api_keys={"anthropic": "sk-x"})))
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    r = store.load()
    assert r.projects_dir == Sourced(tmp_path / "P", Source.FILE) and r.api_keys[Provider.ANTHROPIC].value == "sk-x"

def test_cli_values_are_not_persisted(tmp_path):
    path = tmp_path / "s.json"; store = JsonSettingsStore(path, {}, CliOverrides(model="cli-model"))
    store.save(store.read_file())
    assert "cli-model" not in path.read_text()

def test_corrupt_file_raises_and_is_not_rewritten(tmp_path):
    path = tmp_path / "s.json"; path.write_text("{oops")
    with pytest.raises(SettingsFileError, match="s.json"): JsonSettingsStore(path, {}, CliOverrides()).load()
    assert path.read_text() == "{oops"
```

- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5: Tick "Settings…" in `docs/wiki/plan.md`; commit** `feat(config): settings file store with mode 600`.

---

### Task 6: CLI entry point

**Files:** Create `src/planner/cli.py`, `tests/test_cli.py`; Modify `pyproject.toml` (`[project.scripts] planner = "planner.cli:main"`), `docs/wiki/plan.md`.

**Interfaces:**
- Consumes: `CliOverrides`, `Provider`, `Language`, `mask_key` (Task 4); `JsonSettingsStore`, `default_settings_path`, `SettingsFileError` (Task 5).
- Produces:
  - `build_parser() -> argparse.ArgumentParser` with flags `--provider {anthropic,openai,google,xai,local}`, `--model`, `--api-key`, `--base-url`, `--projects-dir`, `--language {en,it}`, `--host` (default `127.0.0.1`), `--port` (int, default `8765`), `--no-browser`, `--config`, `--log-level` (default from `PLANNER_LOG_LEVEL` or `INFO`)
  - `main(argv: Sequence[str] | None = None) -> int`: parses flags, builds the store (`--config` > `default_settings_path(os.environ)`), loads settings, prints one line per setting with its source (keys masked), warns on stderr when `--host` is not `127.0.0.1`, `localhost` or `::1`, prints `Web server: available from phase 3.`, returns `0`. `SettingsFileError` → message on stderr, returns `2`.

The web server and the browser opening are phase 3 (they need the FastAPI app). The plan.md line moves accordingly.

- [ ] **Step 1: Write the failing tests**

```python
def test_help_lists_flags(capsys):
    with pytest.raises(SystemExit) as e: main(["--help"])
    out = capsys.readouterr().out
    assert e.value.code == 0 and all(f in out for f in ("--provider", "--api-key", "--projects-dir", "--no-browser", "--config"))

def test_main_prints_sources_and_masks_key(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    code = main(["--config", str(tmp_path / "s.json"), "--provider", "anthropic", "--api-key", "sk-ant-secret-123", "--projects-dir", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0 and "sk-…123" in out and "sk-ant-secret-123" not in out and "(cli)" in out

def test_main_does_not_persist_cli_values(tmp_path):
    main(["--config", str(tmp_path / "s.json"), "--model", "m"])
    assert not (tmp_path / "s.json").exists()

def test_non_local_host_warns(tmp_path, capsys):
    main(["--config", str(tmp_path / "s.json"), "--host", "0.0.0.0"])
    assert "warning" in capsys.readouterr().err.lower()

def test_corrupt_settings_exit_code_2(tmp_path, capsys):
    cfg = tmp_path / "s.json"; cfg.write_text("{oops")
    assert main(["--config", str(cfg)]) == 2 and "s.json" in capsys.readouterr().err
```

- [ ] **Step 2–4:** fail → implement → pass; also `uv run planner --help` exits 0.
- [ ] **Step 5: Phase gate:** `uv run pytest --cov=planner --cov-fail-under=90 && uv run ruff check && uv run ruff format --check && uv run mypy src`.
- [ ] **Step 6: In `docs/wiki/plan.md` tick the CLI task, reword it to "…flags; prints resolved settings (server and browser in phase 3)", and add "Start server and open browser from `planner`" to phase 3; commit** `feat(cli): planner entry point with settings overrides`.
