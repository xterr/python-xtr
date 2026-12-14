from __future__ import annotations

from typing import override

from xtr_jinja.decorator import (
    JinjaCallableMarker,
    as_jinja_filter,
    as_jinja_function,
    as_jinja_test,
    jinja_callable_methods_of,
    jinja_callables_declared_on,
)


class _Formatter:
    @as_jinja_filter(name="shout")
    def upper(self, value: str) -> str:
        return value.upper()

    @as_jinja_function
    def greet(self, name: str) -> str:
        return f"Hello {name}"

    def plain(self, value: str) -> str:
        return value


class _Child(_Formatter):
    @as_jinja_test
    def odd(self, value: int) -> bool:
        return value % 2 == 1


class _Silenced(_Formatter):
    @override
    def upper(self, value: str) -> str:
        return value


class _Static:
    @staticmethod
    @as_jinja_filter
    def shout(value: str) -> str:
        return value.upper()


def test_it_reads_every_marker_declared_on_the_methods_of_a_class() -> None:
    assert set(jinja_callables_declared_on(_Formatter)) == {
        JinjaCallableMarker(kind="filter", name="shout"),
        JinjaCallableMarker(kind="function"),
    }


def test_a_subclass_declares_what_it_inherits() -> None:
    assert set(jinja_callables_declared_on(_Child)) == {
        JinjaCallableMarker(kind="filter", name="shout"),
        JinjaCallableMarker(kind="function"),
        JinjaCallableMarker(kind="test"),
    }


def test_an_override_without_the_decorator_declares_nothing() -> None:
    assert set(jinja_callables_declared_on(_Silenced)) == {JinjaCallableMarker(kind="function")}


def test_a_static_method_is_read_through_its_descriptor() -> None:
    assert jinja_callables_declared_on(_Static) == (JinjaCallableMarker(kind="filter"),)


def test_a_function_declares_nothing() -> None:
    assert jinja_callables_declared_on(_Formatter.upper) == ()


def test_an_instance_declares_nothing() -> None:
    assert jinja_callables_declared_on(_Formatter()) == ()


def test_a_class_without_declarations_declares_nothing() -> None:
    class Plain:
        def plain(self) -> None: ...

    assert jinja_callables_declared_on(Plain) == ()


def test_the_markers_are_grouped_by_the_method_declaring_them() -> None:
    assert jinja_callable_methods_of(_Child) == {
        "greet": (JinjaCallableMarker(kind="function"),),
        "odd": (JinjaCallableMarker(kind="test"),),
        "upper": (JinjaCallableMarker(kind="filter", name="shout"),),
    }
