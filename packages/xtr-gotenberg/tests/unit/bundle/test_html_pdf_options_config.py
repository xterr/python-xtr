from __future__ import annotations

from xtr_gotenberg.builder.pdf import HtmlPdfBuilder
from xtr_gotenberg.bundle import HtmlPdfOptionsConfig


def test_it_configures_the_html_pdf_builder() -> None:
    assert HtmlPdfOptionsConfig.builder_class is HtmlPdfBuilder
