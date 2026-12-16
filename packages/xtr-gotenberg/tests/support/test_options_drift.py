"""The drift helpers, on the sample builder: what they let through, what they catch."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from xtr_http_client_contracts import MultipartFile

from tests.support.options_drift import node_types, option_types
from tests.support.sample_builder import SampleBuilder
from xtr_gotenberg.value_object import Cookie


@dataclass(frozen=True, slots=True, kw_only=True)
class _InStep:
    paper_width: float | str | None = None
    landscape: bool | None = None
    cookies: Sequence[Cookie] | None = None
    files: tuple[MultipartFile, ...] | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class _MissingAnOption:
    paper_width: float | str | None = None
    landscape: bool | None = None
    cookies: Sequence[Cookie] | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class _WithAnOptionTooMany(_InStep):
    scale: float | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class _OfAnotherType:
    paper_width: float | None = None
    landscape: bool | None = None
    cookies: Sequence[Cookie] | None = None
    files: tuple[MultipartFile, ...] | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class _HoldingOneValueOfAVariadicSetter:
    paper_width: float | str | None = None
    landscape: bool | None = None
    cookies: Sequence[Cookie] | None = None
    files: MultipartFile | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class _ThatCannotBeLeftUnset:
    paper_width: float | str | None = None
    landscape: bool = False
    cookies: Sequence[Cookie] | None = None
    files: tuple[MultipartFile, ...] | None = None


def test_a_configuration_holding_each_option_as_its_setter_takes_it_matches() -> None:
    assert option_types(_InStep) == node_types(SampleBuilder)


def test_an_option_the_configuration_lacks_is_a_difference() -> None:
    assert option_types(_MissingAnOption) != node_types(SampleBuilder)


def test_an_option_the_builder_lacks_is_a_difference() -> None:
    assert option_types(_WithAnOptionTooMany) != node_types(SampleBuilder)


def test_an_option_of_another_type_is_a_difference() -> None:
    assert option_types(_OfAnotherType) != node_types(SampleBuilder)


def test_one_value_where_the_setter_takes_any_number_of_them_is_a_difference() -> None:
    assert option_types(_HoldingOneValueOfAVariadicSetter) != node_types(SampleBuilder)


def test_an_option_that_cannot_be_left_unset_is_a_difference() -> None:
    assert option_types(_ThatCannotBeLeftUnset) != node_types(SampleBuilder)
