from __future__ import annotations

from xtr_gotenberg.builder.pdf import SetMetadataPdfBuilder
from xtr_gotenberg.bundle import SetMetadataPdfOptionsConfig


def test_it_configures_the_set_metadata_pdf_builder() -> None:
    assert SetMetadataPdfOptionsConfig.builder_class is SetMetadataPdfBuilder
