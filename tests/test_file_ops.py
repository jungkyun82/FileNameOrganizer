import pytest

from src.file_ops import apply_rename_plan, list_files
from src.rename_rules import make_plan


def test_list_files_returns_only_files_sorted(tmp_path):
    (tmp_path / "b.txt").write_text("b")
    (tmp_path / "a.txt").write_text("a")
    (tmp_path / "subdir").mkdir()

    assert list_files(str(tmp_path)) == ["a.txt", "b.txt"]


def test_apply_rename_plan_renames_files_on_disk(tmp_path):
    (tmp_path / "a.jpg").write_text("a")
    (tmp_path / "b.jpg").write_text("b")

    plan = make_plan(
        ["a.jpg", "b.jpg"],
        ["x.jpg", "y.jpg"],
        existing_names={"a.jpg", "b.jpg"},
    )
    renamed = apply_rename_plan(str(tmp_path), plan)

    assert renamed == ["a.jpg", "b.jpg"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["x.jpg", "y.jpg"]


def test_apply_rename_plan_skips_unchanged_names(tmp_path):
    (tmp_path / "a.jpg").write_text("a")
    (tmp_path / "b.jpg").write_text("b")

    plan = make_plan(
        ["a.jpg", "b.jpg"],
        ["a.jpg", "new.jpg"],
        existing_names={"a.jpg", "b.jpg"},
    )
    renamed = apply_rename_plan(str(tmp_path), plan)

    assert renamed == ["b.jpg"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.jpg", "new.jpg"]


def test_apply_rename_plan_refuses_conflicting_plan(tmp_path):
    (tmp_path / "a.jpg").write_text("a")
    (tmp_path / "b.jpg").write_text("b")

    plan = make_plan(
        ["a.jpg", "b.jpg"],
        ["same.jpg", "same.jpg"],
        existing_names={"a.jpg", "b.jpg"},
    )
    with pytest.raises(ValueError):
        apply_rename_plan(str(tmp_path), plan)

    # nothing should have been renamed
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.jpg", "b.jpg"]
