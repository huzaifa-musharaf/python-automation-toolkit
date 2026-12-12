"""Tests for the text_stats script."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import pytest

from text_stats import analyse_text, count_words, format_summary, main, top_words


def test_count_words_lowercases_and_strips_punctuation():
    assert count_words("Hello, hello! Don't stop.") == [
        "hello",
        "hello",
        "don't",
        "stop",
    ]


def test_count_words_empty_text():
    assert count_words("") == []
    assert count_words("   \n\t  ") == []


def test_analyse_text_counts():
    stats = analyse_text("Hello world\nSecond line here\n")
    assert stats["lines"] == 2
    assert stats["words"] == 5
    assert stats["characters"] == len("Hello world\nSecond line here\n")
    assert stats["blank_lines"] == 0
    assert stats["average_words_per_line"] == 2.5
    assert stats["word_counts"]["hello"] == 1


def test_analyse_text_blank_lines():
    stats = analyse_text("one\n\ntwo\n   \nthree\n")
    assert stats["lines"] == 5
    assert stats["blank_lines"] == 2
    assert stats["words"] == 3


def test_analyse_text_empty_file():
    stats = analyse_text("")
    assert stats["lines"] == 0
    assert stats["words"] == 0
    assert stats["characters"] == 0
    assert stats["average_words_per_line"] == 0.0


def test_top_words_most_frequent_first():
    stats = analyse_text("apple banana apple cherry banana apple")
    common = top_words(stats["word_counts"])
    assert common == [("apple", 3), ("banana", 2), ("cherry", 1)]


def test_top_words_limit_and_min_length():
    stats = analyse_text("a an the the the cat cat dog")
    common = top_words(stats["word_counts"], top=2, min_length=3)
    assert common == [("the", 3), ("cat", 2)]


def test_top_words_ties_broken_alphabetically():
    stats = analyse_text("pear apple mango")
    common = top_words(stats["word_counts"])
    assert common == [("apple", 1), ("mango", 1), ("pear", 1)]


def test_format_summary():
    stats = analyse_text("Hello world\nHello again\n")
    summary = format_summary(stats, [("hello", 2), ("world", 1)])
    assert "Lines: 2" in summary
    assert "Words: 4" in summary
    assert "Blank lines: 0" in summary
    assert "Average words per line: 2.0" in summary
    assert "hello: 2" in summary


def test_format_summary_no_common_words():
    stats = analyse_text("")
    summary = format_summary(stats, [])
    assert "(none)" in summary


def test_main_missing_file(tmp_path, capsys):
    assert main([str(tmp_path / "nope.txt")]) == 1
    assert "not found" in capsys.readouterr().err


def test_main_writes_output_file(tmp_path, capsys):
    source = tmp_path / "notes.txt"
    source.write_text("Cats and dogs.\nCats sleep.\n")
    output = tmp_path / "summary.txt"
    assert main([str(source), "--top", "2", "-o", str(output)]) == 0
    printed = capsys.readouterr().out
    assert "Words: 5" in printed
    assert "cats: 2" in printed
    assert "Words: 5" in output.read_text()


def test_main_bad_top_value(tmp_path, capsys):
    source = tmp_path / "notes.txt"
    source.write_text("hello\n")
    assert main([str(source), "--top", "0"]) == 1
    assert "--top" in capsys.readouterr().err
