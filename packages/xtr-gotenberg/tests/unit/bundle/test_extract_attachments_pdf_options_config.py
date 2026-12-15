from __future__ import annotations

from xtr_gotenberg.builder.pdf import ExtractAttachmentsPdfBuilder
from xtr_gotenberg.bundle import ExtractAttachmentsPdfOptionsConfig


def test_it_configures_the_extract_attachments_pdf_builder() -> None:
    assert ExtractAttachmentsPdfOptionsConfig.builder_class is ExtractAttachmentsPdfBuilder
