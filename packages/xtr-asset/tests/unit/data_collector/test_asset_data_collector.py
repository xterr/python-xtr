from __future__ import annotations

from typing import Final

from xtr_http_kernel.data_collector import (
    DataCollectorInterface,
    LateDataCollectorInterface,
    ProfiledRequest,
    TracingDataCollectorInterface,
)
from xtr_http_message import ServerRequest

from xtr_asset.data_collector import AssetDataCollector, AssetLookup, RenderedEntry

_PROFILED: Final = ProfiledRequest(ServerRequest("GET", "/"), 200, {}, {})
_SCRIPT: Final = '<script type="module" src="/build/assets/main-A1.js"></script>'
_PRELOAD: Final = '<link rel="modulepreload" href="/build/assets/vendor-C3.js">'
_STYLESHEET: Final = '<link rel="stylesheet" href="/build/assets/main-A1.css">'
_DEV_SERVER: Final = "http://127.0.0.1:5173"


def _from_the_build() -> tuple[RenderedEntry, RenderedEntry]:
    return (
        RenderedEntry("link", "src/main.ts", None, (_STYLESHEET,), None),
        RenderedEntry("script", "src/main.ts", None, (_SCRIPT, _PRELOAD), None),
    )


def _lookup(path: str) -> AssetLookup:
    return AssetLookup("url", path, "app", f"/build/{path}")


def test_it_is_the_asset_panel() -> None:
    collector = AssetDataCollector()

    assert collector.name == "asset"
    assert isinstance(collector, DataCollectorInterface)
    assert isinstance(collector, TracingDataCollectorInterface)
    assert isinstance(collector, LateDataCollectorInterface)


def test_outside_a_profiled_request_its_traces_keep_nothing() -> None:
    collector = AssetDataCollector()

    collector.rendered_entries.record(_from_the_build()[0])
    collector.lookups.record(_lookup("logo.svg"))

    assert collector.collect(_PROFILED) == {
        "entries": [],
        "lookups": [],
        "tag_count": 0,
        "lookup_count": 0,
        "dev_server": False,
    }


def test_it_counts_the_tags_rendered_and_the_lookups_made() -> None:
    collector = AssetDataCollector()
    collector.begin_request()
    for entry in _from_the_build():
        collector.rendered_entries.record(entry)
    for path in ("logo.svg", "style.css"):
        collector.lookups.record(_lookup(path))

    data = collector.collect(_PROFILED)

    assert (data["tag_count"], data["lookup_count"]) == (3, 2)


def test_it_keeps_each_entry_as_plain_data_in_the_order_rendered() -> None:
    collector = AssetDataCollector()
    collector.begin_request()
    entries = _from_the_build()
    for entry in entries:
        collector.rendered_entries.record(entry)

    data = collector.collect(_PROFILED)

    assert data["entries"] == [entry.to_data() for entry in entries]


def test_it_keeps_each_lookup_as_plain_data_in_the_order_made() -> None:
    collector = AssetDataCollector()
    collector.begin_request()
    lookups = (_lookup("logo.svg"), _lookup("style.css"))
    for lookup in lookups:
        collector.lookups.record(lookup)

    data = collector.collect(_PROFILED)

    assert data["lookups"] == [lookup.to_data() for lookup in lookups]


def test_it_tells_an_entry_was_loaded_from_a_dev_server() -> None:
    collector = AssetDataCollector()
    collector.begin_request()
    collector.rendered_entries.record(
        RenderedEntry("script", "src/main.ts", "app", (_SCRIPT,), _DEV_SERVER)
    )

    assert collector.collect(_PROFILED)["dev_server"] is True


def test_entries_loaded_from_the_build_alone_name_no_dev_server() -> None:
    collector = AssetDataCollector()
    collector.begin_request()
    for entry in _from_the_build():
        collector.rendered_entries.record(entry)

    assert collector.collect(_PROFILED)["dev_server"] is False


def test_an_entry_rendered_after_the_response_started_is_kept_once_it_has_left() -> None:
    collector = AssetDataCollector()
    collector.begin_request()
    early = collector.collect(_PROFILED)

    late_entry = RenderedEntry("script", "src/main.ts", None, (_SCRIPT,), None)
    collector.rendered_entries.record(late_entry)
    late = collector.late_collect(early, _PROFILED)

    assert (early["entries"], late["entries"]) == ([], [late_entry.to_data()])


def test_each_profiled_request_starts_from_nothing() -> None:
    collector = AssetDataCollector()
    collector.begin_request()
    collector.lookups.record(_lookup("logo.svg"))

    collector.begin_request()

    assert collector.collect(_PROFILED)["lookups"] == []
