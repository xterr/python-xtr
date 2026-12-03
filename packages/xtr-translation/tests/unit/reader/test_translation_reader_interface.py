from __future__ import annotations

from xtr_translation.reader import TranslationReaderInterface


def test_an_object_without_read_does_not_satisfy_it() -> None:
    assert not isinstance(object(), TranslationReaderInterface)
