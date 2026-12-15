from __future__ import annotations

from xtr_gotenberg.builder import pdf


def test_every_exported_name_resolves() -> None:
    assert [name for name in pdf.__all__ if not hasattr(pdf, name)] == []


def test_it_exports_one_builder_per_pdf_route() -> None:
    assert len(pdf.__all__) == 34
