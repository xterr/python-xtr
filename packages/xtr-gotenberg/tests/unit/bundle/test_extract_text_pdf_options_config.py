from __future__ import annotations

from xtr_gotenberg.builder.pdf import ExtractTextPdfBuilder
from xtr_gotenberg.bundle import ExtractTextPdfOptionsConfig


def test_it_configures_the_extract_text_pdf_builder() -> None:
    assert ExtractTextPdfOptionsConfig.builder_class is ExtractTextPdfBuilder
