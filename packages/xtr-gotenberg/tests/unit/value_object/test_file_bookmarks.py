from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import FileBookmarkLabel
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.value_object import FileBookmarks


def test_left_to_its_defaults_it_is_the_empty_object_gotenberg_labels_by_title() -> None:
    assert FileBookmarks().to_json() == {}


def test_the_label_sources_are_sent_in_the_order_given() -> None:
    bookmarks = FileBookmarks(label=(FileBookmarkLabel.FILENAME, FileBookmarkLabel.TITLE))

    assert bookmarks.to_json() == {"label": ["filename", "title"]}


def test_the_labels_of_named_files_are_sent_keyed_by_filename() -> None:
    bookmarks = FileBookmarks(labels={"annex.pdf": "Annex"})

    assert bookmarks.to_json() == {"labels": {"annex.pdf": "Annex"}}


def test_it_refuses_a_blank_label_naming_the_file() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"'annex\.pdf'$"):
        _ = FileBookmarks(labels={"main.pdf": "Main", "annex.pdf": " "})
