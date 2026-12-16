from __future__ import annotations

from xtr_gotenberg.builder.pdf import FlattenFormPdfBuilder
from xtr_gotenberg.bundle import FlattenFormPdfOptionsConfig


def test_it_configures_the_flatten_form_pdf_builder() -> None:
    assert FlattenFormPdfOptionsConfig.builder_class is FlattenFormPdfBuilder
