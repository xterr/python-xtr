from __future__ import annotations

from xtr_gotenberg.builder.pdf import MarkdownPdfBuilder
from xtr_gotenberg.bundle import MarkdownPdfOptionsConfig


def test_it_configures_the_markdown_pdf_builder() -> None:
    assert MarkdownPdfOptionsConfig.builder_class is MarkdownPdfBuilder
