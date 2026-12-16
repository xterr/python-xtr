from __future__ import annotations

import math
from typing import TYPE_CHECKING, Final, final, override

import pytest

from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from xtr_gotenberg.builder import AbstractFileBuilder
from xtr_gotenberg.builder.behavior.chromium.pdf_page_properties_behavior import (
    PdfPagePropertiesBehavior,
)
from xtr_gotenberg.enumeration import PaperSize
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

_ROUTE: Final = "/forms/chromium/convert/html"


@final
class _PageBuilder(PdfPagePropertiesBehavior, AbstractFileBuilder):
    """Sends the page properties alone, to the route printing HTML to PDF."""

    @property
    @override
    def _endpoint(self) -> str:
        return _ROUTE.removeprefix("/")


def _builder() -> _PageBuilder:
    return _PageBuilder(
        RecordingClient(), CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED))
    )


_TOGGLES: Final[Mapping[str, str]] = {
    "landscape": "landscape",
    "prefer_css_page_size": "preferCssPageSize",
    "print_background": "printBackground",
    "omit_background": "omitBackground",
    "single_page": "singlePage",
    "native_bookmarks": "nativeBookmarks",
    "native_tagged_pdf": "nativeTaggedPdf",
}
"""Each option turned on or off, by its setter, with the field Gotenberg reads it from."""

_TURNED_OFF: Final[Mapping[str, Callable[[_PageBuilder], _PageBuilder]]] = {
    "landscape": lambda builder: builder.landscape(landscape=False),
    "preferCssPageSize": lambda builder: builder.prefer_css_page_size(prefer=False),
    "printBackground": lambda builder: builder.print_background(print_background=False),
    "omitBackground": lambda builder: builder.omit_background(omit=False),
    "singlePage": lambda builder: builder.single_page(single_page=False),
    "nativeBookmarks": lambda builder: builder.native_bookmarks(native_bookmarks=False),
    "nativeTaggedPdf": lambda builder: builder.native_tagged_pdf(native_tagged_pdf=False),
}
"""Each option turned off, by the field Gotenberg reads it from."""

_LENGTHS: Final[Mapping[str, str]] = {
    "paper_width": "paperWidth",
    "paper_height": "paperHeight",
    "margin_top": "marginTop",
    "margin_bottom": "marginBottom",
    "margin_left": "marginLeft",
    "margin_right": "marginRight",
}
"""Each length, by its setter, with the field Gotenberg reads it from."""

_BACKGROUNDS_TAKEN: Final[Mapping[str, Callable[[_PageBuilder], _PageBuilder]]] = {
    "neither": lambda builder: builder,
    "both": lambda builder: builder.omit_background().print_background(),
    "background kept": lambda builder: builder.omit_background(omit=False),
    "background printed": lambda builder: builder.print_background(),
}
"""Each way of giving the backgrounds Gotenberg takes."""

CONTRACT: Final = BuilderContract(
    _ROUTE,
    _builder,
    node_arguments=dict.fromkeys(_LENGTHS, ("1cm",)),
)


def _set(builder: _PageBuilder, setter: str, *arguments: object) -> _PageBuilder:
    """Call the setter named ``setter`` on ``builder`` with ``arguments``; return the builder."""
    _ = _PageBuilder.configuration_nodes()[setter].setter(builder, *arguments)
    return builder


@pytest.mark.anyio
async def test_every_option_sends_only_what_the_route_reads_as_it_reads_it() -> None:
    CONTRACT.assert_normalizers()
    await CONTRACT.assert_configuration_nodes()


def test_every_field_the_behaviour_writes_is_a_page_property_of_the_route() -> None:
    builder = (
        _builder()
        .paper_size(PaperSize.A4)
        .paper_width("21cm")
        .paper_height(11)
        .margins("1cm", "2cm", "3cm", "4cm")
        .landscape()
        .prefer_css_page_size()
        .scale(0.8)
        .print_background()
        .omit_background()
        .single_page()
        .native_pages("1-5, 8")
        .native_bookmarks()
        .native_tagged_pdf()
    )

    payload = builder.build_payload()

    assert set(payload.body) == {
        "paperSize",
        "paperWidth",
        "paperHeight",
        "marginTop",
        "marginRight",
        "marginBottom",
        "marginLeft",
        "landscape",
        "preferCssPageSize",
        "scale",
        "printBackground",
        "omitBackground",
        "singlePage",
        "nativePages",
        "nativeBookmarks",
        "nativeTaggedPdf",
    }
    CONTRACT.assert_payload(payload)


@pytest.mark.parametrize("setter", list(_TOGGLES))
def test_an_option_given_no_value_is_turned_on(setter: str) -> None:
    builder = _set(_builder(), setter)

    assert builder.build_payload().body == {_TOGGLES[setter]: "true"}


@pytest.mark.parametrize("field", list(_TURNED_OFF))
def test_an_option_given_false_is_sent_turned_off(field: str) -> None:
    builder = _TURNED_OFF[field](_builder())

    assert builder.build_payload().body == {field: "false"}


def test_paper_size_is_sent_by_its_name() -> None:
    builder = _builder().paper_size(PaperSize.TABLOID)

    assert builder.build_payload().body == {"paperSize": "Tabloid"}


@pytest.mark.parametrize("setter", list(_LENGTHS))
@pytest.mark.parametrize(
    ("given", "sent"),
    [(8.5, "8.5in"), (0, "0in"), ("8.5", "8.5in"), ("210mm", "210mm"), ("2.54cm", "2.54cm")],
)
def test_a_length_is_sent_with_its_unit_a_bare_number_in_inches(
    setter: str, given: str | float, sent: str
) -> None:
    builder = _set(_builder(), setter, given)

    assert builder.build_payload().body == {_LENGTHS[setter]: sent}


@pytest.mark.parametrize("setter", list(_LENGTHS))
@pytest.mark.parametrize("given", ["8.5xx", "wide", "", "nanin"])
def test_what_is_no_length_is_refused_naming_it(setter: str, given: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="not a length"):
        _ = _set(_builder(), setter, given)


@pytest.mark.parametrize("setter", list(_LENGTHS))
@pytest.mark.parametrize("given", [-1, "-0.5in", "-2mm"])
def test_a_negative_length_is_refused_naming_it(setter: str, given: str | float) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=f"'{given}'.*0 or more"):
        _ = _set(_builder(), setter, given)


def test_margins_are_given_in_the_order_of_a_css_margin() -> None:
    builder = _builder().margins("1cm", "2cm", 3, "4mm")

    assert builder.build_payload().body == {
        "marginTop": "1cm",
        "marginRight": "2cm",
        "marginBottom": "3in",
        "marginLeft": "4mm",
    }


def test_margins_refusing_one_side_leave_every_side_as_it_was() -> None:
    builder = _builder().margins(1, 1, 1, 1)

    with pytest.raises(InvalidBuilderConfigurationError, match="'-1cm'"):
        _ = builder.margins("2cm", "2cm", "2cm", "-1cm")

    assert set(builder.build_payload().body.values()) == {"1in"}


@pytest.mark.parametrize(("given", "sent"), [(0.1, "0.1"), (1, "1"), (1.25, "1.25"), (2, "2")])
def test_a_scale_chromium_takes_is_sent(given: float, sent: str) -> None:
    assert _builder().scale(given).build_payload().body == {"scale": sent}


@pytest.mark.parametrize("given", [0.09, 2.01, 0, -1, math.nan, math.inf])
def test_a_scale_chromium_does_not_take_is_refused_naming_it(given: float) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"0\.1 to 2"):
        _ = _builder().scale(given)


def test_native_pages_are_sent_as_given() -> None:
    builder = _builder().native_pages("1-5, 8, 11-13")

    assert builder.build_payload().body == {"nativePages": "1-5, 8, 11-13"}


def test_native_pages_given_empty_prints_every_page() -> None:
    builder = _builder().native_pages("1-2").native_pages("")

    assert builder.build_payload().body == {}


def test_a_background_omitted_without_the_page_background_printed_is_refused() -> None:
    builder = _builder().omit_background()

    with pytest.raises(InvalidBuilderConfigurationError, match=r"print_background\(\)"):
        builder._check_background()


def test_a_background_omitted_with_print_background_turned_off_is_refused() -> None:
    builder = _builder().omit_background().print_background(print_background=False)

    with pytest.raises(InvalidBuilderConfigurationError, match=r"print_background\(\)"):
        builder._check_background()


@pytest.mark.parametrize("give", _BACKGROUNDS_TAKEN.values(), ids=list(_BACKGROUNDS_TAKEN))
def test_a_background_kept_or_printed_is_taken(give: Callable[[_PageBuilder], object]) -> None:
    builder = _builder()
    _ = give(builder)

    builder._check_background()


def test_every_setter_but_margins_is_an_option_an_application_may_configure() -> None:
    nodes = _PageBuilder.configuration_nodes()

    assert {name: nodes[name].value_type for name in nodes} == {
        "paper_size": PaperSize,
        **dict.fromkeys(_LENGTHS, str | float),
        **dict.fromkeys(_TOGGLES, bool),
        "scale": float,
        "native_pages": str,
    }


def test_every_setter_hands_back_the_builder() -> None:
    builder = _builder()

    handed_back = [
        builder.paper_size(PaperSize.A4),
        *(_PageBuilder.configuration_nodes()[name].setter(builder, "1cm") for name in _LENGTHS),
        builder.margins(1, 1, 1, 1),
        *(_PageBuilder.configuration_nodes()[name].setter(builder) for name in _TOGGLES),
        builder.scale(1),
        builder.native_pages("1"),
    ]

    assert all(each is builder for each in handed_back)
