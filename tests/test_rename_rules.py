import pytest

from src.rename_rules import (
    TemplateError,
    add_text,
    apply_template,
    build_add_text_plan,
    build_new_name,
    build_replace_text_plan,
    build_template_plan,
    make_plan,
    replace_text,
)


def test_build_new_name_preserves_extension():
    assert build_new_name("photo.JPG", "새이름") == "새이름.JPG"


def test_build_new_name_preserves_multi_dot_extension():
    # Path.suffix only takes the last dot's extension, e.g. "a.tar.gz" -> ".gz".
    assert build_new_name("archive.tar.gz", "backup") == "backup.gz"


def test_build_new_name_handles_no_extension():
    assert build_new_name("README", "새이름") == "새이름"


def test_apply_template_with_padded_sequence():
    assert apply_template("사진_{n:03d}", 7, "IMG_0001") == "사진_007"


def test_apply_template_can_reference_original_name():
    assert apply_template("{name}_final", 1, "draft") == "draft_final"


def test_apply_template_bad_placeholder_raises_template_error():
    with pytest.raises(TemplateError):
        apply_template("{unknown}", 1, "draft")


def test_add_text_prefix():
    assert add_text("report", "2024_", "prefix") == "2024_report"


def test_add_text_suffix():
    assert add_text("report", "_final", "suffix") == "report_final"


def test_replace_text_replaces_all_occurrences():
    assert replace_text("a-b-a-b", "a", "x") == "x-b-x-b"


def test_replace_text_empty_find_is_noop():
    assert replace_text("report", "", "x") == "report"


def test_build_template_plan_increments_per_file():
    names = build_template_plan(["a.jpg", "b.jpg", "c.jpg"], "사진_{n:02d}", start_index=1)
    assert names == ["사진_01.jpg", "사진_02.jpg", "사진_03.jpg"]


def test_build_template_plan_respects_start_index():
    names = build_template_plan(["a.jpg", "b.jpg"], "사진_{n}", start_index=10)
    assert names == ["사진_10.jpg", "사진_11.jpg"]


def test_build_add_text_plan():
    names = build_add_text_plan(["a.jpg", "b.png"], "휴가_", "prefix")
    assert names == ["휴가_a.jpg", "휴가_b.png"]


def test_build_replace_text_plan():
    names = build_replace_text_plan(["draft-1.txt", "draft-2.txt"], "draft", "final")
    assert names == ["final-1.txt", "final-2.txt"]


def test_make_plan_no_conflicts():
    plan = make_plan(
        ["a.jpg", "b.jpg"],
        ["x.jpg", "y.jpg"],
        existing_names={"a.jpg", "b.jpg", "c.jpg"},
    )
    assert not plan.has_conflicts
    assert [item.new_name for item in plan.items] == ["x.jpg", "y.jpg"]


def test_make_plan_detects_duplicate_targets_within_selection():
    # a template that ignores {n} would collapse every file onto one name.
    plan = make_plan(
        ["a.jpg", "b.jpg"],
        ["same.jpg", "same.jpg"],
        existing_names={"a.jpg", "b.jpg"},
    )
    assert plan.has_conflicts
    assert set(plan.conflicts) == {"a.jpg", "b.jpg"}


def test_make_plan_detects_collision_with_untouched_file():
    plan = make_plan(
        ["a.jpg"],
        ["c.jpg"],
        existing_names={"a.jpg", "b.jpg", "c.jpg"},
    )
    assert plan.has_conflicts
    assert plan.conflicts == ["a.jpg"]


def test_make_plan_unchanged_name_is_not_a_false_conflict():
    # if the rule happens to produce the same name a file already has,
    # that's a no-op, not a collision with "itself".
    plan = make_plan(
        ["a.jpg", "b.jpg"],
        ["a.jpg", "new.jpg"],
        existing_names={"a.jpg", "b.jpg"},
    )
    assert not plan.has_conflicts
