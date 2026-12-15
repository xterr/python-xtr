from __future__ import annotations

import dataclasses

from xtr_gotenberg.bundle._pdf_operation_options_config import PdfOperationOptionsConfig


def test_it_holds_the_webhook_the_downloads_and_the_order_of_the_pdfs() -> None:
    assert [field.name for field in dataclasses.fields(PdfOperationOptionsConfig)] == [
        "webhook_configuration",
        "download_from",
        "file_order",
    ]
