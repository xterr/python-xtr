from __future__ import annotations

from xtr_jinja import translation


def test_every_exported_name_resolves() -> None:
    assert [name for name in translation.__all__ if not hasattr(translation, name)] == []


def test_it_exports_the_template_extractor() -> None:
    assert translation.__all__ == ["TemplateExtractor"]
