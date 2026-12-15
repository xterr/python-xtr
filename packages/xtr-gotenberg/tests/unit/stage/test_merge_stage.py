from __future__ import annotations

from xtr_gotenberg.enumeration import FileBookmarkLabel
from xtr_gotenberg.stage import MergeStage
from xtr_gotenberg.value_object import FileBookmarks


def test_a_merge_left_to_its_defaults_sends_only_its_operation() -> None:
    assert MergeStage().to_json() == {"op": "merge"}


def test_the_file_bookmarks_are_sent_as_a_json_object() -> None:
    stage = MergeStage(
        file_bookmarks=FileBookmarks(label=(FileBookmarkLabel.FILENAME,)),
        drop_signatures=True,
    )

    assert stage.to_json() == {
        "op": "merge",
        "fileBookmarks": {"label": ["filename"]},
        "dropSignatures": True,
    }


def test_it_reads_no_file() -> None:
    assert MergeStage().files() == ()
