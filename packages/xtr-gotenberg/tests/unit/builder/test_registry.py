from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Self, final, override

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.sample_builder import EXTRA_HEADERS, SampleBuilder, sample_builder
from xtr_gotenberg.builder._registry import BuilderRegistry, registry_of
from xtr_gotenberg.decorator import configuration_node, normalize_headers, normalize_payload
from xtr_gotenberg.enumeration import Unit
from xtr_gotenberg.exception import LogicError
from xtr_gotenberg.value_object import Cookie

if TYPE_CHECKING:
    from collections.abc import Iterator

_TRACE = "Gotenberg-Trace"


class _Recorder:
    """Keeps what its setters were given, so each has something to do with its value."""

    def __init__(self) -> None:
        self.given: dict[str, object] = {}


class _Mixin(_Recorder):
    @configuration_node
    def cookies(self, cookies: Sequence[Cookie]) -> Self:
        self.given["cookies"] = cookies
        return self

    @normalize_payload("cookies", "downloadFrom")
    def _normalize_json(self, field: str, value: object) -> Iterator[tuple[str, object]]:
        yield field, value


class _Parent(_Recorder):
    @configuration_node
    def landscape(self, landscape: bool = True) -> Self:
        self.given["landscape"] = landscape
        return self

    @configuration_node
    def paper_width(self, width: float | str, unit: Unit = Unit.INCHES) -> Self:
        self.given["paperWidth"] = f"{width}{unit}"
        return self

    @configuration_node
    def files(self, *files: MultipartFile) -> Self:
        self.given["files"] = files
        return self

    def scale(self, scale: float) -> Self:
        self.given["scale"] = scale
        return self

    @normalize_payload("files")
    def _normalize_files(self, field: str, value: object) -> Iterator[tuple[str, object]]:
        yield field, value

    @normalize_headers(_TRACE, EXTRA_HEADERS)
    def _normalize_headers(self, name: str, value: object) -> Iterator[tuple[str, object]]:
        yield name, value


class _Child(_Mixin, _Parent):
    # Decorated again: the option stays, with this setter.
    @configuration_node
    @override
    def landscape(self, landscape: bool = False) -> Self:
        self.given["landscape"] = not landscape
        return self

    # Not decorated: no longer an option an application configures.
    @override
    def paper_width(self, width: float | str, unit: Unit = Unit.INCHES) -> Self:
        self.given["paperWidth"] = f"{width}{Unit.MILLIMETERS}"
        return self

    # Another method for a field the mixin already writes.
    @normalize_payload("downloadFrom")
    def _normalize_downloads(self, field: str, value: object) -> Iterator[tuple[str, object]]:
        yield field, value

    # Not decorated: the headers it wrote go out as they are.
    @override
    def _normalize_headers(self, name: str, value: object) -> Iterator[tuple[str, object]]:
        yield name, value


class _NoValue:
    @configuration_node
    def reset(self) -> Self:
        return self


class _TwoValues(_Recorder):
    @configuration_node
    def paper_size(self, width: float, height: float) -> Self:
        self.given["paperSize"] = (width, height)
        return self


class _ByKeywordOnly(_Recorder):
    @configuration_node
    def scale(self, *, scale: float) -> Self:
        self.given["scale"] = scale
        return self


class _UnknownType(_Recorder):
    @configuration_node
    def cookies(self, cookies: object) -> Self:
        self.given["cookies"] = cookies
        return self


# What an annotation naming a type imported for the type checker alone leaves at run time.
_UnknownType.cookies.__annotations__["cookies"] = "NeverImported"


class _Unannotated(_Recorder):
    @configuration_node
    def scale(self, scale: float) -> Self:
        self.given["scale"] = scale
        return self


# What a setter whose value is written without an annotation leaves at run time.
del _Unannotated.scale.__annotations__["scale"]


class _AnswersToAnyName:
    """What a class may hold that has every attribute it is asked for, the markers too."""

    def __getattr__(self, name: str) -> str:
        return name


@final
class _HoldsAnything(_Recorder):
    anything = _AnswersToAnyName()


def test_it_is_built_once_for_a_class() -> None:
    assert registry_of(_Parent) is registry_of(_Parent)


def test_two_builders_of_a_class_share_what_was_read_from_it() -> None:
    assert registry_of(type(sample_builder())) is registry_of(type(sample_builder()))


def test_each_class_has_a_registry_of_its_own() -> None:
    assert registry_of(_Child) is not registry_of(_Parent)


def test_a_class_declaring_nothing_has_an_empty_registry() -> None:
    assert registry_of(object) == BuilderRegistry({}, {}, {})


def test_an_attribute_answering_to_any_name_declares_nothing() -> None:
    assert registry_of(_HoldsAnything) == BuilderRegistry({}, {}, {})


def test_every_decorated_setter_is_an_option_under_its_own_name() -> None:
    assert sorted(registry_of(_Parent).configuration_nodes) == ["files", "landscape", "paper_width"]


def test_an_option_knows_its_name_and_its_setter() -> None:
    node = registry_of(_Parent).configuration_nodes["landscape"]

    assert (node.name, node.setter) == ("landscape", _Parent.landscape)


def test_an_option_takes_the_type_of_the_setter_s_first_parameter() -> None:
    nodes = registry_of(_Parent).configuration_nodes

    assert nodes["landscape"].value_type is bool
    assert nodes["paper_width"].value_type == float | str


def test_an_option_s_type_is_read_whole() -> None:
    assert registry_of(_Mixin).configuration_nodes["cookies"].value_type == Sequence[Cookie]


def test_a_setter_taking_one_value_is_not_variadic() -> None:
    assert registry_of(_Parent).configuration_nodes["landscape"].variadic is False


def test_a_setter_taking_any_number_of_values_is_variadic_over_their_type() -> None:
    node = registry_of(_Parent).configuration_nodes["files"]

    assert (node.value_type, node.variadic) == (MultipartFile, True)


def test_options_declared_on_a_mixin_and_a_parent_are_inherited() -> None:
    assert sorted(registry_of(_Child).configuration_nodes) == ["cookies", "files", "landscape"]


def test_a_setter_decorated_again_in_a_subclass_replaces_the_inherited_one() -> None:
    assert registry_of(_Child).configuration_nodes["landscape"].setter is _Child.landscape


def test_a_setter_overridden_without_the_decorator_is_no_longer_an_option() -> None:
    assert "paper_width" not in registry_of(_Child).configuration_nodes


def test_the_parent_keeps_the_option_its_subclass_dropped() -> None:
    assert "paper_width" in registry_of(_Parent).configuration_nodes


def test_a_setter_taking_no_value_is_refused_naming_it() -> None:
    with pytest.raises(LogicError, match=r"_NoValue\.reset"):
        _ = registry_of(_NoValue)


def test_a_setter_needing_two_values_is_refused_naming_it() -> None:
    with pytest.raises(LogicError, match=r"_TwoValues\.paper_size"):
        _ = registry_of(_TwoValues)


def test_a_setter_taking_its_value_by_keyword_only_is_refused_naming_it() -> None:
    with pytest.raises(LogicError, match=r"_ByKeywordOnly\.scale"):
        _ = registry_of(_ByKeywordOnly)


def test_a_setter_whose_type_cannot_be_read_at_run_time_is_refused_naming_both() -> None:
    with pytest.raises(LogicError, match=r"_UnknownType\.cookies.*NeverImported"):
        _ = registry_of(_UnknownType)


def test_a_setter_whose_value_has_no_type_is_refused_naming_it() -> None:
    with pytest.raises(LogicError, match=r"_Unannotated\.scale.*annotate"):
        _ = registry_of(_Unannotated)


def test_a_normalizer_is_found_under_every_field_it_names() -> None:
    normalizers = registry_of(_Mixin).payload_normalizers

    assert normalizers == {
        "cookies": _Mixin._normalize_json,
        "downloadFrom": _Mixin._normalize_json,
    }


def test_normalizers_declared_on_a_mixin_and_a_parent_are_inherited() -> None:
    assert sorted(registry_of(_Child).payload_normalizers) == ["cookies", "downloadFrom", "files"]


def test_a_subclass_s_normalizer_for_a_field_replaces_the_inherited_one() -> None:
    normalizers = registry_of(_Child).payload_normalizers

    assert normalizers["downloadFrom"] == _Child._normalize_downloads
    assert normalizers["cookies"] == _Mixin._normalize_json


def test_header_normalizers_are_kept_apart_from_form_field_ones() -> None:
    registry = registry_of(_Parent)

    assert registry.header_normalizers == {
        _TRACE: _Parent._normalize_headers,
        EXTRA_HEADERS: _Parent._normalize_headers,
    }
    assert list(registry.payload_normalizers) == ["files"]


def test_a_normalizer_overridden_without_the_decorator_normalizes_nothing() -> None:
    assert registry_of(_Child).header_normalizers == {}


def test_the_sample_builder_declares_what_its_mixin_and_itself_declare() -> None:
    registry = registry_of(SampleBuilder)

    assert sorted(registry.configuration_nodes) == ["cookies", "files", "landscape", "paper_width"]
    assert sorted(registry.payload_normalizers) == ["cookies", "files"]
    assert sorted(registry.header_normalizers) == [EXTRA_HEADERS]
