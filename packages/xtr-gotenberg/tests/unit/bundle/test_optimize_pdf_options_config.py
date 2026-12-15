from __future__ import annotations

from xtr_gotenberg.builder.pdf import OptimizePdfBuilder
from xtr_gotenberg.bundle import OptimizePdfOptionsConfig


def test_it_configures_the_optimize_pdf_builder() -> None:
    assert OptimizePdfOptionsConfig.builder_class is OptimizePdfBuilder
