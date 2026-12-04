from __future__ import annotations

from xtr_translation.dumper import DumperInterface


def test_an_object_without_dump_does_not_satisfy_it() -> None:
    assert not isinstance(object(), DumperInterface)
