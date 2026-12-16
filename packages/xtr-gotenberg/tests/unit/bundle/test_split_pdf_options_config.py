from __future__ import annotations

import pytest

from xtr_gotenberg.builder.pdf import SplitPdfBuilder
from xtr_gotenberg.bundle import SplitPdfOptionsConfig
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def test_it_configures_the_split_builder() -> None:
    assert SplitPdfOptionsConfig.builder_class is SplitPdfBuilder


def test_chunks_of_one_page_or_more_are_taken() -> None:
    assert SplitPdfOptionsConfig(every=1).every == 1


def test_chunks_of_no_page_are_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"every .* must be 1 or more"):
        _ = SplitPdfOptionsConfig(every=0)
