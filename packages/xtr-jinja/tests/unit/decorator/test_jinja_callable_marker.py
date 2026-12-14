from __future__ import annotations

import pytest

from xtr_jinja.decorator import JinjaCallableMarker
from xtr_jinja.decorator.jinja_callable_marker import JINJA_CALLABLES_ATTRIBUTE
from xtr_jinja.exception import LogicError


def _module_function(value: str) -> str:
    return value


def test_attaching_returns_what_it_marks() -> None:
    class Service:
        def shout(self, value: str) -> str:
            return value.upper()

    assert JinjaCallableMarker(kind="filter").attach_to(Service.shout) is Service.shout


def test_markers_are_read_back_in_the_order_they_were_attached() -> None:
    class Service:
        def shout(self, value: str) -> str:
            return value.upper()

    first = JinjaCallableMarker(kind="filter", name="loud")
    second = JinjaCallableMarker(kind="function", name="louder")
    _ = second.attach_to(first.attach_to(Service.shout))

    assert JinjaCallableMarker.attached_to(Service.shout) == (first, second)


def test_an_unmarked_method_carries_no_marker() -> None:
    class Service:
        def plain(self, value: str) -> str:
            return value

    assert JinjaCallableMarker.attached_to(Service.plain) == ()


def test_a_foreign_value_under_the_attribute_reads_as_no_marker() -> None:
    def stray() -> None: ...

    setattr(stray, JINJA_CALLABLES_ATTRIBUTE, ["not", "markers"])

    assert JinjaCallableMarker.attached_to(stray) == ()


def test_a_function_outside_a_class_is_refused() -> None:
    with pytest.raises(LogicError, match="_module_function"):
        _ = JinjaCallableMarker(kind="filter").attach_to(_module_function)


def test_a_function_local_to_a_function_is_refused() -> None:
    def local(value: str) -> str:
        return value

    with pytest.raises(LogicError, match="local"):
        _ = JinjaCallableMarker(kind="function").attach_to(local)


def test_needing_both_the_context_and_the_environment_is_refused() -> None:
    with pytest.raises(LogicError, match="needs_context"):
        _ = JinjaCallableMarker(kind="filter", needs_context=True, needs_environment=True)


def test_a_test_marked_safe_is_refused() -> None:
    with pytest.raises(LogicError, match="is_safe"):
        _ = JinjaCallableMarker(kind="test", is_safe=True)
