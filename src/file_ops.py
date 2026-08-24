"""Filesystem-level operations: listing a folder and executing a rename plan."""
from __future__ import annotations

from pathlib import Path

from src.rename_rules import RenamePlan


def list_files(folder: str) -> list[str]:
    """Return the names of regular files directly inside `folder`, sorted."""
    return sorted(entry.name for entry in Path(folder).iterdir() if entry.is_file())


def apply_rename_plan(folder: str, plan: RenamePlan) -> list[str]:
    """Rename every item in `plan` on disk.

    Callers must ensure `plan` has no conflicts before calling this. Items
    whose new name matches the original are skipped as no-ops. Returns the
    original names that were actually renamed.
    """
    if plan.has_conflicts:
        raise ValueError("충돌이 있는 계획은 실행할 수 없습니다.")

    base = Path(folder)
    renamed: list[str] = []
    for item in plan.items:
        if item.new_name == item.original_name:
            continue
        (base / item.original_name).rename(base / item.new_name)
        renamed.append(item.original_name)
    return renamed
