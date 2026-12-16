from __future__ import annotations

from xtr_gotenberg.builder.pdf import EncryptPdfBuilder
from xtr_gotenberg.bundle import EncryptPdfOptionsConfig


def test_it_configures_the_encrypt_pdf_builder() -> None:
    assert EncryptPdfOptionsConfig.builder_class is EncryptPdfBuilder
