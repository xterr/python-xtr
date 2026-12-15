from __future__ import annotations

from xtr_gotenberg.builder.pdf import DecryptPdfBuilder
from xtr_gotenberg.bundle import DecryptPdfOptionsConfig


def test_it_configures_the_decrypt_pdf_builder() -> None:
    assert DecryptPdfOptionsConfig.builder_class is DecryptPdfBuilder
