from __future__ import annotations

import math
import re
from typing import TYPE_CHECKING, Final, final, override

import pytest

from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder import AbstractFileBuilder
from xtr_gotenberg.builder.behavior.chromium.screenshot_page_properties_behavior import (
    ScreenshotPagePropertiesBehavior,
)
from xtr_gotenberg.enumeration import ScreenshotFormat
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

_ROUTE: Final = "/forms/chromium/screenshot/html"


@final
class _ScreenshotBuilder(ScreenshotPagePropertiesBehavior, AbstractFileBuilder):
    """Sends to ``forms/chromium/screenshot/html``: the behaviour alone."""

    @property
    @override
    def _endpoint(self) -> str:
        return "forms/chromium/screenshot/html"


def _builder() -> _ScreenshotBuilder:
    return _ScreenshotBuilder(
        RecordingClient(), CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED))
    )


CONTRACT: Final = BuilderContract[_ScreenshotBuilder](_ROUTE, _builder)

type _Setter = Callable[[_ScreenshotBuilder], _ScreenshotBuilder]

_SENT: Final[Mapping[str, tuple[_Setter, str]]] = {
    "width": (lambda builder: builder.width(1280), "1280"),
    "height": (lambda builder: builder.height(720), "720"),
    "clip": (lambda builder: builder.clip(), "true"),
    "selector": (lambda builder: builder.selector("#chart"), "#chart"),
    "format": (lambda builder: builder.format(ScreenshotFormat.WEBP), "webp"),
    "quality": (lambda builder: builder.quality(80), "80"),
    "omitBackground": (lambda builder: builder.omit_background(), "true"),
    "optimizeForSpeed": (lambda builder: builder.optimize_for_speed(), "true"),
    "deviceScaleFactor": (lambda builder: builder.device_scale_factor(2.5), "2.5"),
}
"""Each field the behaviour writes: what sets it, and the text it is sent as."""

_TURNED_OFF: Final[Mapping[str, _Setter]] = {
    "clip": lambda builder: builder.clip(clip=False),
    "omitBackground": lambda builder: builder.omit_background(omit=False),
    "optimizeForSpeed": lambda builder: builder.optimize_for_speed(optimize=False),
}
"""Each flag the behaviour writes, turned off."""


def test_it_writes_every_field_a_screenshot_reads_beyond_a_printed_page() -> None:
    screenshot = set(table_route(_ROUTE).fields)
    printed = set(table_route("/forms/chromium/convert/html").fields)

    # A printed page may leave its background out too, which only a screenshot does alone.
    assert set(_SENT) == (screenshot - printed) | {"omitBackground"}


@pytest.mark.parametrize("field", list(_SENT))
def test_each_field_is_sent_as_the_route_reads_it(field: str) -> None:
    setter, text = _SENT[field]

    assert setter(_builder()).build_payload().body == {field: text}


@pytest.mark.parametrize("field", list(_TURNED_OFF))
def test_a_flag_turned_off_is_sent_as_false(field: str) -> None:
    assert _TURNED_OFF[field](_builder()).build_payload().body == {field: "false"}


def test_every_field_at_once_is_what_the_route_reads() -> None:
    builder = _builder()
    for setter, _ in _SENT.values():
        _ = setter(builder)

    CONTRACT.assert_payload(builder.build_payload())


@pytest.mark.anyio
async def test_each_option_alone_is_what_the_route_reads() -> None:
    await CONTRACT.assert_configuration_nodes()


def test_an_empty_selector_is_no_longer_sent() -> None:
    builder = _builder().selector("#chart").selector("")

    assert builder.build_payload().body == {}


@pytest.mark.parametrize("quality", [1, 100])
def test_the_lowest_and_the_highest_quality_are_taken(quality: int) -> None:
    assert _builder().quality(quality).build_payload().body == {"quality": str(quality)}


@pytest.mark.parametrize("quality", [0, 101, -5])
def test_a_quality_gotenberg_refuses_is_refused_naming_it(quality: int) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=rf"got {re.escape(str(quality))}$"):
        _ = _builder().quality(quality)


def test_a_refused_quality_leaves_the_one_given_before() -> None:
    builder = _builder().quality(60)

    with pytest.raises(InvalidBuilderConfigurationError):
        _ = builder.quality(0)

    assert builder.build_payload().body == {"quality": "60"}


@pytest.mark.parametrize("factor", [math.inf, -math.inf, math.nan])
def test_a_scale_factor_that_is_no_finite_number_is_refused(factor: float) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=re.escape(str(factor))):
        _ = _builder().device_scale_factor(factor)


def test_every_setter_is_an_option_an_application_may_configure() -> None:
    nodes = _ScreenshotBuilder.configuration_nodes()

    assert {name: node.value_type for name, node in nodes.items()} == {
        "width": int,
        "height": int,
        "clip": bool,
        "selector": str,
        "format": ScreenshotFormat,
        "quality": int,
        "omit_background": bool,
        "optimize_for_speed": bool,
        "device_scale_factor": float,
    }


@pytest.mark.parametrize("field", list(_SENT))
def test_each_setter_hands_back_the_builder(field: str) -> None:
    builder = _builder()
    setter, _ = _SENT[field]

    assert setter(builder) is builder
