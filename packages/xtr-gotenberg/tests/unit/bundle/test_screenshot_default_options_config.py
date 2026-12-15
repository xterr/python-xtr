"""Every screenshot builder has its defaults, holding exactly the options it lets be configured."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING, Final, cast, get_protocol_members, get_type_hints

import pytest

from tests.support.facade_services import FacadeServices
from tests.support.options_drift import node_types, option_types
from xtr_gotenberg import GotenbergScreenshotInterface
from xtr_gotenberg.bundle import ScreenshotDefaultOptionsConfig

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_gotenberg.builder import AbstractBuilder
    from xtr_gotenberg.bundle._builder_options_config import BuilderOptionsConfig

_METHODS: Final = sorted(get_protocol_members(GotenbergScreenshotInterface))


def _options(method: str) -> BuilderOptionsConfig:
    """Return the defaults held for ``method`` when nothing is configured."""
    return cast("BuilderOptionsConfig", getattr(ScreenshotDefaultOptionsConfig(), method))


def _made_by(method: str) -> type[AbstractBuilder[object, object]]:
    """Return the class of the builder the facade's ``method`` makes."""
    make = cast(
        "Callable[[], AbstractBuilder[object, object]]",
        getattr(FacadeServices().gotenberg_screenshot(), method),
    )
    return type(make())


def test_it_holds_the_defaults_of_each_method_of_the_screenshot_facade() -> None:
    assert (
        sorted(field.name for field in dataclasses.fields(ScreenshotDefaultOptionsConfig))
        == _METHODS
    )


@pytest.mark.parametrize("method", _METHODS)
def test_each_holds_the_defaults_of_the_builder_its_method_makes(method: str) -> None:
    assert _options(method).builder_class is _made_by(method)


@pytest.mark.parametrize("method", _METHODS)
def test_each_holds_a_default_for_every_option_of_that_builder_and_no_other(method: str) -> None:
    assert option_types(type(_options(method))) == node_types(_made_by(method))


@pytest.mark.parametrize("method", _METHODS)
def test_each_is_annotated_with_the_class_of_its_defaults(method: str) -> None:
    assert get_type_hints(ScreenshotDefaultOptionsConfig)[method] is type(_options(method))


@pytest.mark.parametrize("method", _METHODS)
def test_with_nothing_configured_no_option_has_a_default(method: str) -> None:
    options = _options(method)

    assert {
        field.name: value
        for field in dataclasses.fields(options)
        if (value := cast("object", getattr(options, field.name))) is not None
    } == {}
