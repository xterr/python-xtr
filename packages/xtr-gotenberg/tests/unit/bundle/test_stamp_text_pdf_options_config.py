from __future__ import annotations

from dataclasses import replace

import pytest

from xtr_gotenberg.builder.pdf import StampTextPdfBuilder
from xtr_gotenberg.bundle import StampTextPdfOptionsConfig
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def test_it_configures_the_stamp_text_builder() -> None:
    assert StampTextPdfOptionsConfig.builder_class is StampTextPdfBuilder


def test_a_size_a_color_and_an_opacity_gotenberg_reads_are_taken() -> None:
    config = StampTextPdfOptionsConfig(font_size=0.5, color="#ff0000", opacity=0)

    assert (config.font_size, config.color, config.opacity) == (0.5, "#ff0000", 0)


@pytest.mark.parametrize(
    ("option", "value", "requirement"),
    [
        ("font_size", 0, "greater than 0"),
        ("color", "red", "a #rrggbb color"),
        ("opacity", 1.5, "from 0 to 1"),
    ],
)
def test_a_value_gotenberg_refuses_is_refused_naming_its_option(
    option: str, value: object, requirement: str
) -> None:
    with pytest.raises(
        InvalidBuilderConfigurationError, match=f"{option} .* must be {requirement}"
    ):
        _ = replace(StampTextPdfOptionsConfig(), **{option: value})
