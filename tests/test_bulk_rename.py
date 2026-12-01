"""Tests for the bulk rename script."""

from scripts.bulk_rename import (
    apply_renames,
    build_new_name,
    list_files,
    main,
    plan_renames,
)


def write_file(path, content="x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


def test_build_new_name_find_replace():
    assert build_new_name("IMG_001.jpg", "IMG_", "photo_", "", "", None) == "photo_001.jpg"


def test_build_new_name_keeps_extension():
    assert build_new_name("notes.txt", "", "", "old-", "-final", None) == "old-notes-final.txt"


def test_build_new_name_number_is_zero_padded():
    assert build_new_name("scan.pdf", "", "", "", "", 3) == "scan-003.pdf"


def test_build_new_name_no_change_without_options():
    assert build_new_name("a.txt", "", "", "", "", None) == "a.txt"


def test_list_files_skips_hidden_and_subfolders(tmp_path):
    write_file(tmp_path / "a.txt")
    write_file(tmp_path / ".hidden.txt")
    write_file(tmp_path / "sub" / "b.txt")
    assert list_files(tmp_path, None) == [tmp_path / "a.txt"]


def test_list_files_filters_extensions(tmp_path):
    write_file(tmp_path / "a.txt")
    write_file(tmp_path / "b.md")
    assert list_files(tmp_path, {"txt"}) == [tmp_path / "a.txt"]


def test_plan_renames_skips_unchanged_files(tmp_path):
    a = write_file(tmp_path / "IMG_1.jpg")
    b = write_file(tmp_path / "photo_2.jpg")
    plans = plan_renames([a, b], "IMG_", "photo_", "", "", None)
    assert plans == [(a, tmp_path / "photo_1.jpg")]


def test_plan_renames_skips_existing_target(tmp_path):
    a = write_file(tmp_path / "a.txt")
    write_file(tmp_path / "b.txt")
    plans = plan_renames([a], "a", "b", "", "", None)
    assert plans == []


def test_plan_renames_numbers_in_order(tmp_path):
    a = write_file(tmp_path / "a.txt")
    b = write_file(tmp_path / "b.txt")
    plans = plan_renames([a, b], "", "", "", "", 1)
    assert plans == [(a, tmp_path / "a-001.txt"), (b, tmp_path / "b-002.txt")]


def test_apply_renames_dry_run_changes_nothing(tmp_path):
    a = write_file(tmp_path / "a.txt")
    count = apply_renames([(a, tmp_path / "b.txt")], dry_run=True)
    assert count == 1
    assert a.exists()
    assert not (tmp_path / "b.txt").exists()


def test_apply_renames_actually_renames(tmp_path):
    a = write_file(tmp_path / "a.txt")
    count = apply_renames([(a, tmp_path / "b.txt")], dry_run=False)
    assert count == 1
    assert not a.exists()
    assert (tmp_path / "b.txt").exists()


def test_main_dry_run_via_cli(tmp_path):
    write_file(tmp_path / "IMG_1.jpg")
    result = main([str(tmp_path), "--find", "IMG_", "--replace", "photo_", "--dry-run"])
    assert result == 0
    assert (tmp_path / "IMG_1.jpg").exists()


def test_main_renames_via_cli(tmp_path):
    write_file(tmp_path / "IMG_1.jpg")
    result = main([str(tmp_path), "--find", "IMG_", "--replace", "photo_"])
    assert result == 0
    assert (tmp_path / "photo_1.jpg").exists()


def test_main_rejects_missing_folder(tmp_path):
    assert main([str(tmp_path / "nope"), "--prefix", "x-"]) == 1


def test_main_rejects_no_rename_option(tmp_path):
    assert main([str(tmp_path)]) == 1
