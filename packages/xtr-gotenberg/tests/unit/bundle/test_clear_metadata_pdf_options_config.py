from __future__ import annotations

from xtr_gotenberg.builder.pdf import ClearMetadataPdfBuilder
from xtr_gotenberg.bundle import ClearMetadataPdfOptionsConfig


def test_it_configures_the_clear_metadata_pdf_builder() -> None:
    assert ClearMetadataPdfOptionsConfig.builder_class is ClearMetadataPdfBuilder
