from __future__ import annotations

import pytest

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.value_object import Bookmark


def test_a_bookmark_without_children_sends_an_empty_list_of_them() -> None:
    assert Bookmark("Intro", 1).to_json() == {"title": "Intro", "pageNumber": 1, "children": []}


def test_its_children_are_sent_nested_under_it() -> None:
    bookmark = Bookmark("Part I", 2, (Bookmark("Chapter 1", 3, (Bookmark("1.1", 4),)),))

    assert bookmark.to_json() == {
        "title": "Part I",
        "pageNumber": 2,
        "children": [
            {
                "title": "Chapter 1",
                "pageNumber": 3,
                "children": [{"title": "1.1", "pageNumber": 4, "children": []}],
            }
        ],
    }


@pytest.mark.parametrize("title", ["", "  "])
def test_it_refuses_a_blank_title(title: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="title"):
        _ = Bookmark(title, 1)


def test_it_refuses_a_page_before_the_first() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="'Intro'"):
        _ = Bookmark("Intro", 0)
