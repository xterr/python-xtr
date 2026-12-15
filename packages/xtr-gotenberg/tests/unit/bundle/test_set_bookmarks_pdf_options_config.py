from __future__ import annotations

from xtr_gotenberg.builder.pdf import SetBookmarksPdfBuilder
from xtr_gotenberg.bundle import SetBookmarksPdfOptionsConfig


def test_it_configures_the_set_bookmarks_pdf_builder() -> None:
    assert SetBookmarksPdfOptionsConfig.builder_class is SetBookmarksPdfBuilder
