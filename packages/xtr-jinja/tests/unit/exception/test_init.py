from __future__ import annotations

from xtr_jinja import exception
from xtr_jinja.exception import JinjaError

_EXPORTED: tuple[type[JinjaError], ...] = (
    exception.JinjaError,
    exception.JinjaRuntimeError,
    exception.LogicError,
)


def test_every_exported_name_resolves() -> None:
    assert [name for name in exception.__all__ if not hasattr(exception, name)] == []


def test_it_exports_every_error_this_library_raises() -> None:
    assert sorted(exception.__all__) == sorted(error.__name__ for error in _EXPORTED)


def test_every_error_it_exports_derives_from_the_base() -> None:
    assert [error for error in _EXPORTED if not issubclass(error, JinjaError)] == []
