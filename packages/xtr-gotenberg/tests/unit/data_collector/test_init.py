from __future__ import annotations

from xtr_gotenberg import data_collector


def test_it_exports_the_collector_the_traced_client_and_what_a_call_keeps() -> None:
    assert sorted(data_collector.__all__) == [
        "GotenbergDataCollector",
        "TraceableGotenbergClient",
        "TracedCall",
    ]


def test_every_exported_name_resolves() -> None:
    assert [name for name in data_collector.__all__ if not hasattr(data_collector, name)] == []
