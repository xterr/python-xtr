from __future__ import annotations

from xtr_jinja import decorator


def test_every_exported_name_resolves() -> None:
    assert [name for name in decorator.__all__ if not hasattr(decorator, name)] == []


def test_it_exports_the_decorators_their_marker_and_its_readers() -> None:
    assert sorted(decorator.__all__) == [
        "JinjaCallableKind",
        "JinjaCallableMarker",
        "as_jinja_filter",
        "as_jinja_function",
        "as_jinja_test",
        "jinja_callable_methods_of",
        "jinja_callables_declared_on",
    ]
