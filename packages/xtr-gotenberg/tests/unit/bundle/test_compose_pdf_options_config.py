from __future__ import annotations

from dataclasses import replace

import pytest

from xtr_gotenberg.builder.pdf import ComposePdfBuilder
from xtr_gotenberg.bundle import ComposePdfOptionsConfig
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def test_it_configures_the_compose_builder() -> None:
    assert ComposePdfOptionsConfig.builder_class is ComposePdfBuilder


def test_one_side_of_the_page_may_be_configured_alone() -> None:
    assert ComposePdfOptionsConfig(paper_width="210mm").paper_width == "210mm"


@pytest.mark.parametrize("option", ["paper_width", "paper_height"])
def test_a_side_of_no_length_is_refused(option: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=f"{option} .* greater than 0"):
        _ = replace(ComposePdfOptionsConfig(), **{option: "0mm"})


@pytest.mark.parametrize("option", ["paper_width", "paper_height"])
def test_what_is_no_length_is_refused_naming_it(option: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=f"{option} of .*is not a length"):
        _ = replace(ComposePdfOptionsConfig(), **{option: "wide"})
