from __future__ import annotations

from xtr_gotenberg.builder.pdf import ReadBookmarksPdfBuilder
from xtr_gotenberg.bundle import ReadBookmarksPdfOptionsConfig


def test_it_configures_the_read_bookmarks_pdf_builder() -> None:
    assert ReadBookmarksPdfOptionsConfig.builder_class is ReadBookmarksPdfBuilder
