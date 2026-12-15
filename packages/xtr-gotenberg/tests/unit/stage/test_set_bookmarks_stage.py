from __future__ import annotations

import pytest

from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.stage import SetBookmarksStage
from xtr_gotenberg.value_object import Bookmark


def test_the_outline_is_sent_as_a_json_array() -> None:
    outline = (Bookmark("Intro", 1), Bookmark("Body", 2, (Bookmark("Detail", 3),)))

    assert SetBookmarksStage(outline).to_json() == {
        "op": "set-bookmarks",
        "bookmarks": [bookmark.to_json() for bookmark in outline],
    }


def test_an_outline_without_a_bookmark_is_missing_one() -> None:
    with pytest.raises(MissingRequiredFieldError, match="bookmark"):
        _ = SetBookmarksStage(())


def test_it_reads_no_file() -> None:
    assert SetBookmarksStage((Bookmark("Intro", 1),)).files() == ()
