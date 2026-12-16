from __future__ import annotations

from xtr_gotenberg.builder.pdf import PipePdfBuilder
from xtr_gotenberg.bundle import PipePdfOptionsConfig


def test_it_configures_the_pipe_pdf_builder() -> None:
    assert PipePdfOptionsConfig.builder_class is PipePdfBuilder
