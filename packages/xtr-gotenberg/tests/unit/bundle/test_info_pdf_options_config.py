from __future__ import annotations

from xtr_gotenberg.builder.pdf import InfoPdfBuilder
from xtr_gotenberg.bundle import InfoPdfOptionsConfig


def test_it_configures_the_info_pdf_builder() -> None:
    assert InfoPdfOptionsConfig.builder_class is InfoPdfBuilder
