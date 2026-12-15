from __future__ import annotations

from xtr_jinja import data_collector


def test_every_exported_name_resolves() -> None:
    assert [name for name in data_collector.__all__ if not hasattr(data_collector, name)] == []


def test_it_exports_the_collector() -> None:
    assert data_collector.__all__ == ["JinjaDataCollector"]
