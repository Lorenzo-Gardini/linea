"""Projects folder validation for onboarding and settings (UC1 AC2-AC3, UC13)."""

import os
from pathlib import Path

from pydantic import BaseModel


class FolderCheck(BaseModel):
    path: str
    exists: bool
    writable: bool
    created: bool


class InvalidFolder(Exception):
    pass


def check_folder(path: str, create: bool) -> FolderCheck:
    if not path.strip():
        raise InvalidFolder("the folder path is empty")
    try:
        expanded = Path(path).expanduser()
        if not expanded.is_absolute():  # relative paths would depend on where planner was started
            raise InvalidFolder(f"{path} is not an absolute path")
        folder = expanded.resolve()
        folder.exists()
    except (RuntimeError, ValueError) as e:  # unknown ~user, NUL bytes
        raise InvalidFolder(f"{path!r} is not a valid folder path: {e}") from e
    if folder.exists() and not folder.is_dir():
        raise InvalidFolder(f"{folder} is a file, not a folder")
    created = False
    if not folder.exists() and create:
        try:
            folder.mkdir(parents=True)
        except OSError as e:
            raise InvalidFolder(f"cannot create {folder}: {e.strerror}") from e
        created = True
    exists = folder.is_dir()
    return FolderCheck(
        path=str(folder),
        exists=exists,
        writable=exists and os.access(folder, os.W_OK),
        created=created,
    )
