from __future__ import annotations

import math

import pytest

from xtr_gotenberg.builder.behavior.office import NativeWatermarkBehavior
from xtr_gotenberg.builder.pdf.office_pdf_builder import OfficePdfBuilder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def test_native_watermark_text_is_drawn_on_every_page(builder: OfficePdfBuilder) -> None:
    body = builder.native_watermark_text("CONFIDENTIAL").build_payload().body

    assert body == {"nativeWatermarkText": "CONFIDENTIAL"}


def test_an_empty_native_watermark_text_draws_none(builder: OfficePdfBuilder) -> None:
    body = builder.native_watermark_text("CONFIDENTIAL").native_watermark_text("").build_payload()

    assert body.body == {}


@pytest.mark.parametrize("color", ["#7ffe7f", "#FF0000", "#00aAbB"])
def test_native_watermark_color_is_sent_as_given(builder: OfficePdfBuilder, color: str) -> None:
    body = builder.native_watermark_color(color).build_payload().body

    assert body == {"nativeWatermarkColor": color}


@pytest.mark.parametrize("color", ["red", "#fff", "7ffe7f", "#gg0000", "#7ffe7f0", "#7ffe7f\n"])
def test_native_watermark_color_other_than_rrggbb_is_refused(
    builder: OfficePdfBuilder, color: str
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="#rrggbb"):
        _ = builder.native_watermark_color(color)


@pytest.mark.parametrize("size", [0, 48])
def test_native_watermark_font_size_is_sent_in_points(builder: OfficePdfBuilder, size: int) -> None:
    body = builder.native_watermark_font_size(size).build_payload().body

    assert body == {"nativeWatermarkFontSize": str(size)}


def test_native_watermark_font_size_below_0_is_refused(builder: OfficePdfBuilder) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="0 or more"):
        _ = builder.native_watermark_font_size(-1)


@pytest.mark.parametrize(("degrees", "sent"), [(45, "45"), (-30.5, "-30.5"), (0, "0")])
def test_native_watermark_rotation_is_sent_in_degrees(
    builder: OfficePdfBuilder, degrees: float, sent: str
) -> None:
    body = builder.native_watermark_rotation(degrees).build_payload().body

    assert body == {"nativeWatermarkRotation": sent}


@pytest.mark.parametrize("degrees", [math.nan, math.inf, -math.inf])
def test_native_watermark_rotation_that_is_no_number_is_refused(
    builder: OfficePdfBuilder, degrees: float
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="angle"):
        _ = builder.native_watermark_rotation(degrees)


def test_native_watermark_font_is_sent_by_its_name(builder: OfficePdfBuilder) -> None:
    body = builder.native_watermark_font("Liberation Sans").build_payload().body

    assert body == {"nativeWatermarkFont": "Liberation Sans"}


def test_native_tiled_watermark_text_is_repeated_across_every_page(
    builder: OfficePdfBuilder,
) -> None:
    body = builder.native_tiled_watermark_text("DRAFT").build_payload().body

    assert body == {"nativeTiledWatermarkText": "DRAFT"}


def test_an_empty_native_tiled_watermark_text_draws_none(builder: OfficePdfBuilder) -> None:
    body = builder.native_tiled_watermark_text("DRAFT").native_tiled_watermark_text("")

    assert body.build_payload().body == {}


def test_a_watermark_and_a_tiled_watermark_together_are_refused(
    builder: OfficePdfBuilder,
) -> None:
    _ = builder.native_watermark_text("CONFIDENTIAL").native_tiled_watermark_text("DRAFT")

    with pytest.raises(InvalidBuilderConfigurationError, match="empty text"):
        builder._check_single_watermark()


def test_either_watermark_alone_passes_the_check(builder: OfficePdfBuilder) -> None:
    _ = builder.native_watermark_text("CONFIDENTIAL").native_tiled_watermark_text("DRAFT")

    builder.native_watermark_text("")._check_single_watermark()


def test_no_watermark_passes_the_check(builder: OfficePdfBuilder) -> None:
    builder._check_single_watermark()


def test_every_setter_hands_back_the_builder(builder: OfficePdfBuilder) -> None:
    returned = [
        builder.native_watermark_text("CONFIDENTIAL"),
        builder.native_watermark_color("#ff0000"),
        builder.native_watermark_font_size(40),
        builder.native_watermark_rotation(45),
        builder.native_watermark_font("Helvetica"),
        builder.native_tiled_watermark_text("DRAFT"),
    ]

    assert all(setter is builder for setter in returned)


def test_every_option_is_one_an_application_may_configure() -> None:
    nodes = OfficePdfBuilder.configuration_nodes()
    expected: dict[str, object] = {
        "native_watermark_text": str,
        "native_watermark_color": str,
        "native_watermark_font_size": int,
        "native_watermark_rotation": float,
        "native_watermark_font": str,
        "native_tiled_watermark_text": str,
    }

    assert {name: nodes[name].value_type for name in expected} == expected


def test_it_declares_no_other_option() -> None:
    declared = {name for name in vars(NativeWatermarkBehavior) if not name.startswith("_")}

    assert declared == {
        "native_watermark_text",
        "native_watermark_color",
        "native_watermark_font_size",
        "native_watermark_rotation",
        "native_watermark_font",
        "native_tiled_watermark_text",
    }
