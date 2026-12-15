from __future__ import annotations

from xtr_gotenberg.builder.pdf import RedactPdfBuilder
from xtr_gotenberg.bundle import RedactPdfOptionsConfig


def test_it_configures_the_redact_pdf_builder() -> None:
    assert RedactPdfOptionsConfig.builder_class is RedactPdfBuilder
