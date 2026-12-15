from __future__ import annotations

from dataclasses import replace
from typing import Final

import pytest

from xtr_gotenberg.bundle._chromium_pdf_options_config import ChromiumPdfOptionsConfig
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

_LENGTHS: Final = (
    "paper_width",
    "paper_height",
    "margin_top",
    "margin_bottom",
    "margin_left",
    "margin_right",
)


@pytest.mark.parametrize("option", _LENGTHS)
def test_a_length_of_0_or_more_is_taken(option: str) -> None:
    config = replace(ChromiumPdfOptionsConfig(), **{option: "0mm"})

    assert getattr(config, option) == "0mm"


@pytest.mark.parametrize("option", _LENGTHS)
def test_a_negative_length_is_refused_naming_it(option: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=f"{option} .* must be a length of"):
        _ = replace(ChromiumPdfOptionsConfig(), **{option: -1})


@pytest.mark.parametrize("option", _LENGTHS)
def test_what_is_no_length_is_refused_naming_it(option: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=f"{option} of .*is not a length"):
        _ = replace(ChromiumPdfOptionsConfig(), **{option: "8.5xx"})


@pytest.mark.parametrize("scale", [0.1, 2])
def test_a_scale_chromium_takes_is_taken(scale: float) -> None:
    assert ChromiumPdfOptionsConfig(scale=scale).scale == scale


@pytest.mark.parametrize("scale", [0.05, 2.5])
def test_a_scale_outside_what_chromium_takes_is_refused(scale: float) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"scale .* from 0\.1 to 2"):
        _ = ChromiumPdfOptionsConfig(scale=scale)


def test_the_background_may_be_dropped_where_it_is_printed() -> None:
    config = ChromiumPdfOptionsConfig(print_background=True, omit_background=True)

    assert (config.print_background, config.omit_background) == (True, True)


@pytest.mark.parametrize("print_background", [None, False])
def test_the_background_dropped_where_it_is_not_printed_is_refused(
    print_background: bool | None,
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="omit_background needs"):
        _ = ChromiumPdfOptionsConfig(print_background=print_background, omit_background=True)


def test_the_background_kept_needs_no_printed_background() -> None:
    assert ChromiumPdfOptionsConfig(omit_background=False).omit_background is False


def test_the_options_of_every_chromium_page_are_checked_too() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="wait_delay"):
        _ = ChromiumPdfOptionsConfig(wait_delay="soon")
