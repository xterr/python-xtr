from __future__ import annotations

from xtr_translation.loader import LoaderInterface


def test_an_object_without_load_does_not_satisfy_it() -> None:
    assert not isinstance(object(), LoaderInterface)
