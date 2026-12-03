from __future__ import annotations

from xtr_translation.extractor import ExtractorInterface


def test_an_object_without_extract_does_not_satisfy_it() -> None:
    assert not isinstance(object(), ExtractorInterface)
