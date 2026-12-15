from __future__ import annotations

from typing import Self, assert_type

from tests.support.sample_builder import SampleBuilder, sample_builder
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.decorator._marker import is_configuration_node


class _Options:
    def __init__(self) -> None:
        self.given: dict[str, object] = {}

    @configuration_node
    def landscape(self, landscape: bool = True) -> Self:
        self.given["landscape"] = landscape
        return self

    def scale(self, scale: float) -> Self:
        self.given["scale"] = scale
        return self


def test_it_hands_back_the_setter_it_was_given() -> None:
    def landscape(options: _Options, landscape: bool = True) -> _Options:
        options.given["landscape"] = landscape
        return options

    assert configuration_node(landscape) is landscape


def test_a_decorated_setter_is_marked() -> None:
    assert is_configuration_node(_Options.landscape)


def test_a_setter_left_undecorated_is_not_marked() -> None:
    assert not is_configuration_node(_Options.scale)


def test_a_decorated_setter_still_does_what_it_did() -> None:
    builder = sample_builder()

    _ = builder.landscape(landscape=False)

    assert builder.get_body_bag().all() == {"landscape": False}


def test_decorated_setters_keep_their_signatures_so_calls_chain_as_the_builder() -> None:
    builder = sample_builder()

    # Checked twice: basedpyright and ty refuse a chain that lost the builder's type, or a
    # setter that lost a parameter, when the suite is type-checked; and it runs.
    chained = (
        builder.landscape()
        .paper_width("210mm")
        .cookies([])
        .landscape(landscape=False)
        .paper_width(width=8.5)
        .files()
        .file_name("report")
        .trace("order-42")
    )

    _ = assert_type(chained, SampleBuilder)
    assert chained is builder
