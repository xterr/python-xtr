from __future__ import annotations

import dataclasses

from xtr_gotenberg.bundle._pdf_read_options_config import PdfReadOptionsConfig


def test_it_holds_the_downloads_and_the_order_of_the_pdfs_and_no_webhook() -> None:
    assert [field.name for field in dataclasses.fields(PdfReadOptionsConfig)] == [
        "download_from",
        "file_order",
    ]
