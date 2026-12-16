from __future__ import annotations

from xtr_gotenberg import jinja


def test_every_exported_name_resolves() -> None:
    assert [name for name in jinja.__all__ if not hasattr(jinja, name)] == []


def test_it_exports_the_template_extension() -> None:
    assert jinja.__all__ == ["GotenbergJinjaExtension"]
