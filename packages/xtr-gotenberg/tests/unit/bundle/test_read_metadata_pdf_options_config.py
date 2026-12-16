from __future__ import annotations

from xtr_gotenberg.builder.pdf import ReadMetadataPdfBuilder
from xtr_gotenberg.bundle import ReadMetadataPdfOptionsConfig


def test_it_configures_the_read_metadata_pdf_builder() -> None:
    assert ReadMetadataPdfOptionsConfig.builder_class is ReadMetadataPdfBuilder
