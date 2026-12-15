from __future__ import annotations

from xtr_gotenberg.builder.pdf import SelectPdfBuilder
from xtr_gotenberg.bundle import SelectPdfOptionsConfig


def test_it_configures_the_select_pdf_builder() -> None:
    assert SelectPdfOptionsConfig.builder_class is SelectPdfBuilder
