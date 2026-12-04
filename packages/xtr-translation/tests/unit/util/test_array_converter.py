"""Dotted message ids grow into a tree, except where a prefix already holds a message."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from xtr_translation.util import expand_to_tree

if TYPE_CHECKING:
    from xtr_translation.util import Tree


@pytest.mark.parametrize(
    ("messages", "expected"),
    [
        (
            {"foo1": "bar", "foo.bar": "value"},
            {"foo1": "bar", "foo": {"bar": "value"}},
        ),
        (
            {"foo.bar": "value1", "foo.bar.test": "value2"},
            {"foo": {"bar": "value1", "bar.test": "value2"}},
        ),
        (
            {
                "foo.level2.level3.level4": "value1",
                "foo.level2": "value2",
                "foo.bar": "value3",
            },
            {
                "foo": {
                    "level2": "value2",
                    "level2.level3.level4": "value1",
                    "bar": "value3",
                }
            },
        ),
        (
            {
                "foo.": "foo.",
                ".bar": ".bar",
                "abc.abc": "value",
                "bcd.bcd.": "value",
                ".cde.cde.": "value",
                ".def.def": "value",
            },
            {
                "foo.": "foo.",
                ".bar": ".bar",
                "abc": {"abc": "value"},
                "bcd": {"bcd.": "value"},
                ".cde": {"cde.": "value"},
                ".def": {"def": "value"},
            },
        ),
    ],
)
def test_dump(messages: dict[str, str], expected: Tree) -> None:
    assert expand_to_tree(messages) == expected


def test_a_message_on_a_prefix_folds_the_deeper_branch_back_into_dotted_ids() -> None:
    tree = expand_to_tree({"foo.bar.baz": "deep", "foo.bar.qux": "other", "foo": "top"})

    assert tree == {"foo": "top", "foo.bar.baz": "deep", "foo.bar.qux": "other"}


@pytest.mark.parametrize("message_id", ["", ".", ".."])
def test_an_id_made_only_of_dots_stays_as_written(message_id: str) -> None:
    assert expand_to_tree({message_id: "value", "a.b": "c"}) == {
        message_id: "value",
        "a": {"b": "c"},
    }
