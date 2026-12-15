from __future__ import annotations

from xtr_gotenberg.builder.pdf import UrlPdfBuilder
from xtr_gotenberg.bundle import UrlPdfOptionsConfig


def test_it_configures_the_url_pdf_builder() -> None:
    assert UrlPdfOptionsConfig.builder_class is UrlPdfBuilder
