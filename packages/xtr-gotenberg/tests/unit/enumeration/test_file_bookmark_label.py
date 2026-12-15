from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import FileBookmarkLabel


@pytest.mark.parametrize("source", list(FileBookmarkLabel))
def test_a_label_source_is_sent_as_the_value_gotenberg_reads(source: FileBookmarkLabel) -> None:
    assert f"{source}" == source.value


def test_a_label_source_is_read_back_from_its_value() -> None:
    assert FileBookmarkLabel("filename") is FileBookmarkLabel.FILENAME
