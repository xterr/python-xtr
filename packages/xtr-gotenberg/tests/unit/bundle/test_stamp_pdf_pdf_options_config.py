from __future__ import annotations

from dataclasses import replace

import pytest

from xtr_gotenberg.builder.pdf import StampPdfPdfBuilder
from xtr_gotenberg.bundle import StampPdfPdfOptionsConfig
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def test_it_configures_the_stamp_pdf_builder() -> None:
    assert StampPdfPdfOptionsConfig.builder_class is StampPdfPdfBuilder


def test_a_scale_and_an_opacity_gotenberg_reads_are_taken() -> None:
    config = StampPdfPdfOptionsConfig(scale=0.5, opacity=1)

    assert (config.scale, config.opacity) == (0.5, 1)


@pytest.mark.parametrize(
    ("option", "value", "requirement"),
    [("scale", 0, "greater than 0"), ("opacity", 2, "from 0 to 1")],
)
def test_a_value_gotenberg_refuses_is_refused_naming_its_option(
    option: str, value: float, requirement: str
) -> None:
    with pytest.raises(
        InvalidBuilderConfigurationError, match=f"{option} .* must be {requirement}"
    ):
        _ = replace(StampPdfPdfOptionsConfig(), **{option: value})
