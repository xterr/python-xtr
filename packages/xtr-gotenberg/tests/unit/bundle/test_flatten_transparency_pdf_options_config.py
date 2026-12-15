from __future__ import annotations

from xtr_gotenberg.builder.pdf import FlattenTransparencyPdfBuilder
from xtr_gotenberg.bundle import FlattenTransparencyPdfOptionsConfig


def test_it_configures_the_flatten_transparency_pdf_builder() -> None:
    assert FlattenTransparencyPdfOptionsConfig.builder_class is FlattenTransparencyPdfBuilder
