from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import StampPosition, StandardFont
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage import StampTextStage


def test_only_the_text_is_sent_when_nothing_else_is_given() -> None:
    assert StampTextStage("DRAFT").to_json() == {"op": "stamp-text", "text": "DRAFT"}


def test_every_option_is_sent_under_its_name_as_native_json() -> None:
    stage = StampTextStage(
        "DRAFT",
        pages="1",
        x=10,
        y=20.5,
        position=StampPosition.CENTER,
        font_size=20.5,
        font=StandardFont.COURIER,
        color="#FF0000",
        opacity=0.5,
        rotation=45,
    )

    assert stage.to_json() == {
        "op": "stamp-text",
        "text": "DRAFT",
        "pages": "1",
        "x": 10,
        "y": 20.5,
        "position": "center",
        "fontSize": 20.5,
        "font": "Courier",
        "color": "#FF0000",
        "opacity": 0.5,
        "rotation": 45,
    }


def test_empty_text_is_missing() -> None:
    with pytest.raises(MissingRequiredFieldError, match="text"):
        _ = StampTextStage("")


@pytest.mark.parametrize("font_size", [0, -1])
def test_a_font_size_of_0_or_less_is_refused(font_size: float) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="font_size"):
        _ = StampTextStage("DRAFT", font_size=font_size)


@pytest.mark.parametrize("color", ["red", "ff0000", "#f00", "#ff00001", "#gg0000"])
def test_a_color_that_is_not_hash_and_six_hexadecimal_digits_is_refused(color: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="color"):
        _ = StampTextStage("DRAFT", color=color)


def test_an_opacity_above_1_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="opacity"):
        _ = StampTextStage("DRAFT", opacity=1.5)


def test_it_reads_no_file() -> None:
    assert StampTextStage("DRAFT").files() == ()
