from __future__ import annotations

from xtr_gotenberg.builder.pdf import AutotagPdfBuilder
from xtr_gotenberg.bundle import AutotagPdfOptionsConfig


def test_it_configures_the_autotag_pdf_builder() -> None:
    assert AutotagPdfOptionsConfig.builder_class is AutotagPdfBuilder
