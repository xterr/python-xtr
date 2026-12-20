from __future__ import annotations

from xtr_asset import data_collector


def test_it_exports_the_collector_the_traced_services_and_what_they_note() -> None:
    assert sorted(data_collector.__all__) == [
        "AssetDataCollector",
        "AssetLookup",
        "RenderedEntry",
        "TraceableEntryTagRenderer",
        "TraceablePackages",
    ]


def test_every_exported_name_resolves() -> None:
    assert [name for name in data_collector.__all__ if not hasattr(data_collector, name)] == []
