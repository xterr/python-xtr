from __future__ import annotations

from xtr_gotenberg.builder.pdf import InsertPdfBuilder
from xtr_gotenberg.bundle import InsertPdfOptionsConfig


def test_it_configures_the_insert_pdf_builder() -> None:
    assert InsertPdfOptionsConfig.builder_class is InsertPdfBuilder
