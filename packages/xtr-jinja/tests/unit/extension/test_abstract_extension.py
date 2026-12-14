from __future__ import annotations

from typing import TYPE_CHECKING, override

from xtr_jinja.extension import AbstractExtension

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping


class _Shouting(AbstractExtension):
    @override
    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        return {"shout": str.upper}


def test_it_adds_no_filters() -> None:
    assert AbstractExtension().get_filters() == {}


def test_it_adds_no_functions() -> None:
    assert AbstractExtension().get_functions() == {}


def test_it_adds_no_tests() -> None:
    assert AbstractExtension().get_tests() == {}


def test_it_adds_no_globals() -> None:
    assert AbstractExtension().get_globals() == {}


def test_it_adds_no_tags() -> None:
    assert tuple(AbstractExtension().get_tags()) == ()


def test_it_sets_no_environment_attributes() -> None:
    assert AbstractExtension().get_environment_attributes() == {}


def test_a_subclass_overriding_one_getter_keeps_the_others_empty() -> None:
    assert _Shouting().get_functions() == {}


def test_an_extension_reads_as_its_class_name() -> None:
    assert repr(_Shouting()) == "_Shouting"
