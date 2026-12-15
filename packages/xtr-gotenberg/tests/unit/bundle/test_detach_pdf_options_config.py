from __future__ import annotations

from xtr_gotenberg.builder.pdf import DetachPdfBuilder
from xtr_gotenberg.bundle import DetachPdfOptionsConfig


def test_it_configures_the_detach_pdf_builder() -> None:
    assert DetachPdfOptionsConfig.builder_class is DetachPdfBuilder
