from __future__ import annotations

from xtr_gotenberg.builder.pdf import ListAttachmentsPdfBuilder
from xtr_gotenberg.bundle import ListAttachmentsPdfOptionsConfig


def test_it_configures_the_list_attachments_pdf_builder() -> None:
    assert ListAttachmentsPdfOptionsConfig.builder_class is ListAttachmentsPdfBuilder
