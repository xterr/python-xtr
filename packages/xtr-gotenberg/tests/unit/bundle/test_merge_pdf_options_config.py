from __future__ import annotations

from xtr_gotenberg.builder.pdf import MergePdfBuilder
from xtr_gotenberg.bundle import MergePdfOptionsConfig


def test_it_configures_the_merge_pdf_builder() -> None:
    assert MergePdfOptionsConfig.builder_class is MergePdfBuilder
