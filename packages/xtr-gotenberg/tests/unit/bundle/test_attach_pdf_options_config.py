from __future__ import annotations

from xtr_gotenberg.builder.pdf import AttachPdfBuilder
from xtr_gotenberg.bundle import AttachPdfOptionsConfig


def test_it_configures_the_attach_pdf_builder() -> None:
    assert AttachPdfOptionsConfig.builder_class is AttachPdfBuilder
