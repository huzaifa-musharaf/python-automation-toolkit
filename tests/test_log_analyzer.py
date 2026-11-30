"""Tests for the log analyser script."""

from scripts.log_analyzer import (
    analyse_lines,
    format_summary,
    main,
    parse_line,
    top_messages,
)


def write_log(path, content):
    path.write_text(content, encoding="utf-8")
    return path


def sample_lines():
    return [
        "2026-11-28 10:00:01 INFO Server started",
        "2026-11-28 10:00:02 WARNING Disk space low",
        "2026-11-28 10:00:03 ERROR Connection refused",
        "2026-11-28 10:00:04 ERROR Connection refused",
        "2026-11-28 10:00:05 DEBUG Retrying request",
        "a line with no level at all",
    ]


def test_parse_line_finds_level_and_message():
    assert parse_line("2026-11-28 10:00:01 INFO Server started") == ("INFO", "Server started")


def test_parse_line_is_case_insensitive():
    assert parse_line("error something broke") == ("ERROR", "something broke")


def test_parse_line_returns_none_without_level():
    assert parse_line("just some plain text") is None


def test_parse_line_does_not_match_partial_word():
    # "INFORMATION" is not the INFO level.
    assert parse_line("INFORMATION about the run") is None


def test_analyse_lines_counts_levels():
    stats = analyse_lines(sample_lines())
    assert stats["total_lines"] == 6
    assert stats["levels"] == {"INFO": 1, "WARNING": 1, "ERROR": 2, "DEBUG": 1, "OTHER": 1}


def test_analyse_lines_counts_repeated_messages():
    stats = analyse_lines(sample_lines())
    assert stats["messages"]["Connection refused"] == 2
    assert stats["messages"]["Server started"] == 1


def test_analyse_lines_level_filter():
    stats = analyse_lines(sample_lines(), level_filter="ERROR")
    assert stats["levels"] == {"ERROR": 2}
    assert stats["messages"] == {"Connection refused": 2}


def test_top_messages_orders_by_count_then_name():
    ranked = top_messages({"b message": 2, "a message": 2, "c message": 1}, 2)
    assert ranked == [("a message", 2), ("b message", 2)]


def test_format_summary_lists_levels_and_top_message():
    stats = analyse_lines(sample_lines())
    summary = format_summary(stats, 1)
    assert "Total lines: 6" in summary
    assert "ERROR: 2" in summary
    assert "2x  Connection refused" in summary


def test_main_missing_file_returns_error(tmp_path):
    assert main([str(tmp_path / "no-such.log")]) == 1


def test_main_writes_summary_to_output_file(tmp_path):
    log = write_log(tmp_path / "app.log", "\n".join(sample_lines()))
    output = tmp_path / "summary.txt"
    assert main([str(log), "--output", str(output)]) == 0
    assert "Total lines: 6" in output.read_text(encoding="utf-8")
    assert "ERROR: 2" in output.read_text(encoding="utf-8")


def test_main_top_zero_returns_error(tmp_path):
    log = write_log(tmp_path / "app.log", "INFO hello\n")
    assert main([str(log), "--top", "0"]) == 1
