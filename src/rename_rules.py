"""Pure filename-renaming logic: compute new names for a batch of files.

Every rule here operates on a file's stem (name without extension) only --
build_new_name always reattaches the original extension, so no rule can
change a file's extension.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal


class TemplateError(ValueError):
    """Raised when a template string can't be applied (bad placeholder)."""


def build_new_name(original_name: str, new_stem: str) -> str:
    ext = Path(original_name).suffix
    return f"{new_stem}{ext}"


def apply_template(template: str, index: int, original_stem: str) -> str:
    """Replace a stem entirely using a template with {n} (sequence number)
    and {name} (original stem) placeholders, e.g. "사진_{n:03d}"."""
    try:
        return template.format(n=index, name=original_stem)
    except (KeyError, IndexError, ValueError) as exc:
        raise TemplateError(f"템플릿을 적용할 수 없습니다: {exc}") from exc


def add_text(original_stem: str, text: str, position: Literal["prefix", "suffix"]) -> str:
    if position == "prefix":
        return f"{text}{original_stem}"
    return f"{original_stem}{text}"


def replace_text(original_stem: str, find: str, replace: str) -> str:
    if not find:
        return original_stem
    return original_stem.replace(find, replace)


@dataclass(frozen=True)
class RenamePlanItem:
    original_name: str
    new_name: str


@dataclass(frozen=True)
class RenamePlan:
    items: list[RenamePlanItem]
    conflicts: list[str]

    @property
    def has_conflicts(self) -> bool:
        return bool(self.conflicts)


def build_template_plan(
    file_names: list[str], template: str, start_index: int
) -> list[str]:
    new_names = []
    for offset, name in enumerate(file_names):
        stem = Path(name).stem
        new_stem = apply_template(template, start_index + offset, stem)
        new_names.append(build_new_name(name, new_stem))
    return new_names


def build_add_text_plan(
    file_names: list[str], text: str, position: Literal["prefix", "suffix"]
) -> list[str]:
    new_names = []
    for name in file_names:
        stem = Path(name).stem
        new_stem = add_text(stem, text, position)
        new_names.append(build_new_name(name, new_stem))
    return new_names


def build_replace_text_plan(file_names: list[str], find: str, replace: str) -> list[str]:
    new_names = []
    for name in file_names:
        stem = Path(name).stem
        new_stem = replace_text(stem, find, replace)
        new_names.append(build_new_name(name, new_stem))
    return new_names


def make_plan(
    file_names: list[str], new_names: list[str], existing_names: set[str]
) -> RenamePlan:
    """Pair up original/new names and flag every conflict: two selected
    files landing on the same new name, or a new name colliding with a
    file in the folder that isn't being renamed (and isn't renaming
    itself, i.e. the name is unchanged)."""
    selected = set(file_names)
    untouched_existing = existing_names - selected

    new_name_counts: dict[str, int] = {}
    for new_name in new_names:
        new_name_counts[new_name] = new_name_counts.get(new_name, 0) + 1

    conflicts: list[str] = []
    for original, new_name in zip(file_names, new_names):
        is_duplicate_target = new_name_counts[new_name] > 1
        collides_with_untouched = new_name != original and new_name in untouched_existing
        if is_duplicate_target or collides_with_untouched:
            conflicts.append(original)

    items = [
        RenamePlanItem(original_name=original, new_name=new_name)
        for original, new_name in zip(file_names, new_names)
    ]
    return RenamePlan(items=items, conflicts=conflicts)
