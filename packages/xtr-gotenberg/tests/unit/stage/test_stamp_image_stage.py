from __future__ import annotations

import pytest
from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.enumeration import StampPosition
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage import StampImageStage

_LOGO = MultipartFile(b"\x89PNG", "logo (2).png")


def test_the_image_is_named_by_the_file_it_reads() -> None:
    assert StampImageStage(_LOGO).to_json() == {"op": "stamp-image", "image": "logo (2).png"}


def test_every_option_is_sent_under_its_name_as_native_json() -> None:
    stage = StampImageStage(
        _LOGO,
        pages="1",
        x=1,
        y=2,
        position=StampPosition.BOTTOM_RIGHT,
        width=100,
        height=50.5,
        opacity=1,
        rotation=-15,
    )

    assert stage.to_json() == {
        "op": "stamp-image",
        "image": "logo (2).png",
        "pages": "1",
        "x": 1,
        "y": 2,
        "position": "bottom-right",
        "width": 100,
        "height": 50.5,
        "opacity": 1,
        "rotation": -15,
    }


def test_it_reads_the_image() -> None:
    assert StampImageStage(_LOGO).files() == (_LOGO,)


@pytest.mark.parametrize("name", ["logo.PNG", "photo.jpg", "photo.JPEG", ".png"])
def test_a_png_or_jpeg_image_is_taken_in_any_case(name: str) -> None:
    assert StampImageStage(MultipartFile(b"\x00", name)).files()[0].filename == name


@pytest.mark.parametrize("name", ["logo.gif", "logo", "logo.png.svg"])
def test_an_image_gotenberg_cannot_tell_the_type_of_is_refused(name: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"\.png, \.jpg or \.jpeg"):
        _ = StampImageStage(MultipartFile(b"\x00", name))


def test_an_opacity_below_0_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="opacity"):
        _ = StampImageStage(_LOGO, opacity=-0.5)
