from __future__ import annotations

from xtr_gotenberg.builder.pdf import ConvertColorsPdfBuilder
from xtr_gotenberg.bundle import ConvertColorsPdfOptionsConfig


def test_it_configures_the_convert_colors_pdf_builder() -> None:
    assert ConvertColorsPdfOptionsConfig.builder_class is ConvertColorsPdfBuilder
