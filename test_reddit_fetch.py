"""Tests for the subreddit list loader in reddit_fetch.py (no browser, no network)."""
import os

import pytest

import reddit_fetch
from reddit_fetch import load_subs


def test_no_built_in_list():
    assert not hasattr(reddit_fetch, "DEFAULT_SUBS")
    assert not hasattr(reddit_fetch, "SUBS")


def test_missing_file_stops_and_says_what_to_do(tmp_path):
    with pytest.raises(SystemExit) as e:
        load_subs(str(tmp_path / "subreddits.txt"))
    msg = str(e.value)
    assert "subreddits.txt" in msg and "subreddits.example.txt" in msg


def test_reads_names_skips_comments_and_blanks(tmp_path):
    f = tmp_path / "subreddits.txt"
    f.write_text("# my list\n\nSaaS\n  webdev  \nselfhosted  # trailing note\n", encoding="utf-8")
    assert load_subs(str(f)) == ["SaaS", "webdev", "selfhosted"]


def test_r_prefix_is_optional(tmp_path):
    f = tmp_path / "subreddits.txt"
    f.write_text("r/SaaS\n/r/webdev\nhttps://www.reddit.com/r/selfhosted/\n", encoding="utf-8")
    assert load_subs(str(f)) == ["SaaS", "webdev", "selfhosted"]


def test_duplicates_dropped_case_insensitive(tmp_path):
    f = tmp_path / "subreddits.txt"
    f.write_text("SaaS\nsaas\nwebdev\n", encoding="utf-8")
    assert load_subs(str(f)) == ["SaaS", "webdev"]


def test_invalid_names_skipped_with_warning(tmp_path, capsys):
    f = tmp_path / "subreddits.txt"
    f.write_text("SaaS\nnot a sub\nx\n", encoding="utf-8")
    assert load_subs(str(f)) == ["SaaS"]
    err = capsys.readouterr().err
    assert "not a sub" in err and "'x'" in err


def test_file_with_no_valid_names_stops(tmp_path):
    f = tmp_path / "subreddits.txt"
    f.write_text("# everything commented out\n# SaaS\n", encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        load_subs(str(f))
    assert "no valid subreddit names" in str(e.value)


def test_example_file_is_valid():
    example = os.path.join(reddit_fetch.HERE, "subreddits.example.txt")
    assert len(load_subs(example)) >= 3


def test_default_path_is_next_to_the_script():
    assert reddit_fetch.SUBS_FILE == os.path.join(reddit_fetch.HERE, "subreddits.txt")
