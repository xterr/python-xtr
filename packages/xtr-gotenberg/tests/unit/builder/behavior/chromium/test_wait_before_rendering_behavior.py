from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest

from tests.unit.builder.behavior.chromium.chromium_builder import ChromiumBuilder, chromium_builder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from collections.abc import Callable

_SENT: Final[dict[str, tuple[Callable[[ChromiumBuilder, str], ChromiumBuilder], str]]] = {
    "waitDelay": (lambda builder, value: builder.wait_delay(value), "1.5s"),
    "waitForExpression": (
        lambda builder, value: builder.wait_for_expression(value),
        "window.ready === true",
    ),
    "waitForSelector": (lambda builder, value: builder.wait_for_selector(value), "#chart.ready"),
    "waitForWindowStatus": (
        lambda builder, value: builder.wait_for_window_status(value),
        "ready",
    ),
}
"""Each field the behaviour writes: what sets it, and a value it is sent as given."""


@pytest.mark.parametrize("field", list(_SENT))
def test_each_field_is_sent_as_it_is_given(field: str) -> None:
    setter, value = _SENT[field]

    assert setter(chromium_builder(), value).build_payload().body == {field: value}


@pytest.mark.parametrize("field", list(_SENT))
def test_an_empty_value_is_no_longer_sent(field: str) -> None:
    setter, value = _SENT[field]

    builder = setter(setter(chromium_builder(), value), "")

    assert builder.build_payload().body == {}


@pytest.mark.parametrize("delay", ["2s", "500ms", "1h2m3.5s", "0", ".5s", "10us", "3µs", "7ns"])
def test_a_delay_gotenberg_reads_is_taken(delay: str) -> None:
    assert chromium_builder().wait_delay(delay).build_payload().body == {"waitDelay": delay}


@pytest.mark.parametrize("delay", ["2", "2 s", "two seconds", "-1s", "1d", "s"])
def test_a_delay_gotenberg_cannot_read_is_refused_naming_it(delay: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=repr(delay)):
        _ = chromium_builder().wait_delay(delay)


def test_every_setter_is_an_option_an_application_may_configure() -> None:
    nodes = ChromiumBuilder.configuration_nodes()

    assert [
        nodes[name].value_type
        for name in (
            "wait_delay",
            "wait_for_expression",
            "wait_for_selector",
            "wait_for_window_status",
        )
    ] == [str, str, str, str]


@pytest.mark.parametrize("field", list(_SENT))
def test_each_setter_hands_back_the_builder(field: str) -> None:
    builder = chromium_builder()
    setter, value = _SENT[field]

    assert setter(builder, value) is builder
