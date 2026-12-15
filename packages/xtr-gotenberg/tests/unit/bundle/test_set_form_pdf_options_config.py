from __future__ import annotations

from xtr_gotenberg.builder.pdf import SetFormPdfBuilder
from xtr_gotenberg.bundle import SetFormPdfOptionsConfig


def test_it_configures_the_set_form_pdf_builder() -> None:
    assert SetFormPdfOptionsConfig.builder_class is SetFormPdfBuilder
