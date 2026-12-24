"""Tests for the search phrase loader in fetch_pain.py (no network)."""
import os

import pytest

from fetch_pain import load_queries

HERE = os.path.dirname(os.path.abspath(__file__))


def test_comma_separated_phrases():
    assert load_queries("is there a tool for, how do you deal with") == [
        "is there a tool for", "how do you deal with"]


def test_file_skips_comments_and_blanks(tmp_path):
    f = tmp_path / "q.txt"
    f.write_text("# header\n\nfirst phrase\n  # indented comment\nsecond phrase\n",
                 encoding="utf-8")
    assert load_queries("@" + str(f)) == ["first phrase", "second phrase"]


def test_missing_file_stops_and_says_what_to_do(tmp_path):
    with pytest.raises(SystemExit) as e:
        load_queries("@" + str(tmp_path / "pain-queries.txt"))
    msg = str(e.value)
    assert "pain-queries.txt" in msg and "pain-queries.example.txt" in msg


def test_example_file_is_valid():
    assert len(load_queries("@" + os.path.join(HERE, "pain-queries.example.txt"))) >= 3
