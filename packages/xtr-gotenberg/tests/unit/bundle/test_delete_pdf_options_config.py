from __future__ import annotations

from xtr_gotenberg.builder.pdf import DeletePdfBuilder
from xtr_gotenberg.bundle import DeletePdfOptionsConfig


def test_it_configures_the_delete_pdf_builder() -> None:
    assert DeletePdfOptionsConfig.builder_class is DeletePdfBuilder
