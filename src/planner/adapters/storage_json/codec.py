"""Project file format (docs/wiki/10-storage-and-configuration.md)."""

import json

from planner.domain import Project, check_invariants

SCHEMA_VERSION = 1

_KEY_ORDER = (
    "id",
    "title",
    "goal",
    "context",
    "next_node_seq",
    "revision",
    "created_at",
    "updated_at",
    "nodes",
    "chat",
)


class UnsupportedSchema(Exception):
    def __init__(self, found: object) -> None:
        super().__init__(
            f"schema_version {found} is newer than the supported {SCHEMA_VERSION}; "
            "update Planner to open this file"
        )


def dump_project(project: Project) -> str:
    data = project.model_dump(mode="json")
    ordered = {"schema_version": SCHEMA_VERSION, **{key: data[key] for key in _KEY_ORDER}}
    return json.dumps(ordered, indent=2, ensure_ascii=False) + "\n"


def load_project(text: str) -> Project:
    """Parse a project file. Raises ValueError, UnsupportedSchema, ValidationError or
    DomainError; the caller treats all of them as an unreadable file."""
    data = json.loads(text)  # JSONDecodeError is a ValueError
    if not isinstance(data, dict) or "schema_version" not in data:
        raise ValueError("not a Planner project file: schema_version missing")
    version = data.pop("schema_version")
    if type(version) is not int or version < 1:  # bool is an int subclass: excluded on purpose
        raise ValueError(f"invalid schema_version {version!r}")
    if version > SCHEMA_VERSION:
        raise UnsupportedSchema(version)
    project = Project.model_validate(data)
    check_invariants(project)
    return project
