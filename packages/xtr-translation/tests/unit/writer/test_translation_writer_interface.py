from __future__ import annotations

from xtr_translation.writer import TranslationWriterInterface


def test_an_object_without_write_does_not_satisfy_it() -> None:
    assert not isinstance(object(), TranslationWriterInterface)
