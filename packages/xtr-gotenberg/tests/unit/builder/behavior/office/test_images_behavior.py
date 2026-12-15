from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest

from xtr_gotenberg.builder.behavior.office import ImagesBehavior
from xtr_gotenberg.builder.pdf.office_pdf_builder import OfficePdfBuilder
from xtr_gotenberg.enumeration import ImageResolutionDpi
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

_TOGGLES: Final[Mapping[str, str]] = {
    "native_lossless_image_compression": "nativeLosslessImageCompression",
    "native_reduce_image_resolution": "nativeReduceImageResolution",
}
"""Each option turned on or off, by its setter, with the field Gotenberg reads it from."""


def _setter(name: str) -> Callable[..., object]:
    """Return the setter ``name`` as its class declares it, called with the builder first."""
    return OfficePdfBuilder.configuration_nodes()[name].setter


@pytest.mark.parametrize("quality", [1, 75, 100])
def test_native_quality_is_sent_as_the_jpeg_quality(
    builder: OfficePdfBuilder, quality: int
) -> None:
    assert builder.native_quality(quality).build_payload().body == {"nativeQuality": str(quality)}


@pytest.mark.parametrize("quality", [0, 101, -5])
def test_native_quality_outside_1_to_100_is_refused(
    builder: OfficePdfBuilder, quality: int
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="from 1 to 100"):
        _ = builder.native_quality(quality)


def test_native_max_image_resolution_is_sent_in_dots_per_inch(builder: OfficePdfBuilder) -> None:
    body = builder.native_max_image_resolution(ImageResolutionDpi.DPI_600).build_payload().body

    assert body == {"nativeMaxImageResolution": "600"}


@pytest.mark.parametrize("pixels", [0, 3072])
def test_downscale_images_to_is_sent_in_pixels(builder: OfficePdfBuilder, pixels: int) -> None:
    assert builder.downscale_images_to(pixels).build_payload().body == {
        "downscaleImagesTo": str(pixels)
    }


def test_downscale_images_to_below_0_is_refused(builder: OfficePdfBuilder) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="0 or more"):
        _ = builder.downscale_images_to(-1)


@pytest.mark.parametrize(("name", "field"), _TOGGLES.items())
def test_an_option_is_turned_on_by_its_bare_call(
    builder: OfficePdfBuilder, name: str, field: str
) -> None:
    _ = _setter(name)(builder)

    assert builder.build_payload().body == {field: "true"}


@pytest.mark.parametrize(("enabled", "sent"), [(True, "true"), (False, "false")])
@pytest.mark.parametrize(("name", "field"), _TOGGLES.items())
def test_an_option_is_sent_as_given(
    builder: OfficePdfBuilder, name: str, field: str, enabled: bool, sent: str
) -> None:
    _ = _setter(name)(builder, enabled)

    assert builder.build_payload().body == {field: sent}


def test_every_setter_hands_back_the_builder(builder: OfficePdfBuilder) -> None:
    returned = [
        builder.native_quality(80),
        builder.native_max_image_resolution(ImageResolutionDpi.DPI_150),
        builder.downscale_images_to(2048),
        *(_setter(name)(builder) for name in _TOGGLES),
    ]

    assert all(setter is builder for setter in returned)


def test_every_option_is_one_an_application_may_configure() -> None:
    nodes = OfficePdfBuilder.configuration_nodes()
    expected: dict[str, object] = {
        "native_quality": int,
        "native_max_image_resolution": ImageResolutionDpi,
        "downscale_images_to": int,
        **dict.fromkeys(_TOGGLES, bool),
    }

    assert {name: nodes[name].value_type for name in expected} == expected


def test_it_declares_no_other_option() -> None:
    declared = {name for name in vars(ImagesBehavior) if not name.startswith("_")}

    assert declared == {
        "native_quality",
        "native_max_image_resolution",
        "downscale_images_to",
        *_TOGGLES,
    }
