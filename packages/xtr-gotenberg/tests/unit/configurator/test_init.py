from __future__ import annotations

from xtr_gotenberg import configurator


def test_every_exported_name_resolves() -> None:
    assert [name for name in configurator.__all__ if not hasattr(configurator, name)] == []


def test_it_exports_the_builder_configurator() -> None:
    assert configurator.__all__ == ["BuilderConfigurator"]
