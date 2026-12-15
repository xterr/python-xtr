from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, final, get_type_hints, override

from xtr_dependency_injection import Target

from tests.support.builds import build_state, builder_of, definition_of, services_of
from xtr_jinja.bundle import ATTRIBUTE_EXTENSION_TAG, EXTENSION_TAG, AttributeExtensionPass
from xtr_jinja.decorator import as_jinja_filter
from xtr_jinja.extension import AbstractExtension, AttributeExtension

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from xtr_dependency_injection import Definition
    from xtr_dependency_injection.builder.service_configurator import BuildState


@final
class _Formatting:
    @as_jinja_filter(name="reverse")
    def reverse(self, value: str) -> str:
        return value[::-1]

    @as_jinja_filter()
    def shout(self, value: str) -> str:
        return value.upper()


@final
class _Plain:
    def reverse(self, value: str) -> str:
        return value[::-1]


@final
class _DecoratedExtension(AbstractExtension):
    @as_jinja_filter()
    def shout(self, value: str) -> str:
        return value.upper()

    @override
    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        return {"shout": self.shout}


def _wrapping(state: BuildState) -> list[Definition]:
    return [
        definition_of(state, service, qualifier)
        for service, qualifier in builder_of(state).find_tagged_service_ids(EXTENSION_TAG)
        if service is AttributeExtension
    ]


def test_a_class_declaring_template_callables_is_read_once() -> None:
    assert AttributeExtensionPass.classes_declaring_callables(_Formatting) == (_Formatting,)


def test_a_class_declaring_none_is_not_read() -> None:
    assert AttributeExtensionPass.classes_declaring_callables(_Plain) == ()


def test_an_extension_class_is_left_to_its_own_getters() -> None:
    assert AttributeExtensionPass.classes_declaring_callables(_DecoratedExtension) == ()


def test_anything_but_a_class_is_not_read() -> None:
    assert AttributeExtensionPass.classes_declaring_callables(_Formatting.reverse) == ()


def test_a_class_read_is_registered_and_tagged() -> None:
    state = build_state()

    AttributeExtensionPass.autoconfigure_from_attribute(
        _Formatting, _Formatting, services_of(state)
    )

    assert definition_of(state, _Formatting).get_tag(ATTRIBUTE_EXTENSION_TAG) == [{}]


def test_a_class_the_application_registered_is_tagged_in_place() -> None:
    state = build_state()
    registered = services_of(state).set(_Formatting)

    AttributeExtensionPass.autoconfigure_from_attribute(
        _Formatting, _Formatting, services_of(state)
    )

    assert definition_of(state, _Formatting) is registered
    assert registered.has_tag(ATTRIBUTE_EXTENSION_TAG)


def test_every_tagged_service_becomes_an_extension_of_the_environment() -> None:
    state = build_state()
    _ = services_of(state).set(_Formatting).add_tag(ATTRIBUTE_EXTENSION_TAG)

    AttributeExtensionPass().process(builder_of(state))

    [definition] = _wrapping(state)
    build = definition.provider
    assert callable(build)
    extension = build(_Formatting())
    assert isinstance(extension, AttributeExtension)
    assert set(extension.get_filters()) == {"reverse", "shout"}


def test_the_extension_asks_for_the_service_it_was_made_from() -> None:
    state = build_state()
    _ = services_of(state).set(_Formatting).add_tag(ATTRIBUTE_EXTENSION_TAG)

    AttributeExtensionPass().process(builder_of(state))

    [definition] = _wrapping(state)
    assert callable(definition.provider)
    assert get_type_hints(definition.provider)["service"] is _Formatting


def test_a_qualified_service_is_asked_for_by_its_qualifier() -> None:
    state = build_state()
    _ = services_of(state).set(_Formatting, qualifier="loud").add_tag(ATTRIBUTE_EXTENSION_TAG)

    AttributeExtensionPass().process(builder_of(state))

    [definition] = _wrapping(state)
    assert callable(definition.provider)
    hints = get_type_hints(definition.provider, include_extras=True)
    assert hints["service"] == Annotated[_Formatting, Target("loud")]


def test_without_a_tagged_service_nothing_is_added() -> None:
    state = build_state()

    AttributeExtensionPass().process(builder_of(state))

    assert _wrapping(state) == []
