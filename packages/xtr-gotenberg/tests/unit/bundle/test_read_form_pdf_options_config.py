from __future__ import annotations

from xtr_gotenberg.builder.pdf import ReadFormPdfBuilder
from xtr_gotenberg.bundle import ReadFormPdfOptionsConfig


def test_it_configures_the_read_form_pdf_builder() -> None:
    assert ReadFormPdfOptionsConfig.builder_class is ReadFormPdfBuilder
