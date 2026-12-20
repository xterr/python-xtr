from __future__ import annotations

import pytest

from xtr_asset import EntryNotFoundError, ManifestEntry
from xtr_asset.entry._entry_graph import EntryGraph, is_stylesheet

# main imports a and b; both import shared, which imports the vendor chunk.
ENTRIES = {
    "src/main.ts": ManifestEntry(
        "main.js", css=("main.css",), imports=("_a.js", "_b.js"), is_entry=True
    ),
    "_a.js": ManifestEntry("a.js", css=("a.css", "shared.css"), imports=("_shared.js",)),
    "_b.js": ManifestEntry("b.js", imports=("_shared.js",)),
    "_shared.js": ManifestEntry("shared.js", css=("shared.css",), imports=("_vendor.js",)),
    "_vendor.js": ManifestEntry("vendor.js", integrity="sha384-V"),
    "src/admin.ts": ManifestEntry("admin.js", imports=("_gone.js", "_b.js"), is_entry=True),
}


def _graph(name: str) -> EntryGraph:
    return EntryGraph.read(name, ENTRIES, "the entry points")


def test_a_chunk_comes_after_the_chunks_it_imports_and_once() -> None:
    assert [chunk.file for chunk in _graph("src/main.ts").chunks] == [
        "vendor.js",
        "shared.js",
        "a.js",
        "b.js",
    ]


def test_the_entry_runs_before_its_chunks_are_preloaded() -> None:
    assert _graph("src/main.ts").scripts() == (
        ("script", "main.js"),
        ("modulepreload", "vendor.js"),
        ("modulepreload", "shared.js"),
        ("modulepreload", "a.js"),
        ("modulepreload", "b.js"),
    )


def test_the_stylesheets_are_the_entry_s_then_its_chunks_each_once() -> None:
    assert _graph("src/main.ts").stylesheets() == (
        ("stylesheet", "main.css"),
        ("stylesheet", "shared.css"),
        ("stylesheet", "a.css"),
    )


def test_an_import_the_manifest_has_no_entry_for_is_skipped() -> None:
    assert [chunk.file for chunk in _graph("src/admin.ts").chunks] == [
        "vendor.js",
        "shared.js",
        "b.js",
    ]


def test_the_integrity_of_a_file_is_the_one_the_manifest_writes() -> None:
    assert _graph("src/main.ts").integrities == {"vendor.js": "sha384-V"}


def test_a_name_that_is_no_entry_point_offers_every_entry_point_closest_first() -> None:
    with pytest.raises(EntryNotFoundError) as caught:
        _ = _graph("src/admi.ts")

    assert caught.value.alternatives == ("src/admin.ts", "src/main.ts")


def test_a_manifest_without_entry_points_offers_none() -> None:
    with pytest.raises(EntryNotFoundError) as caught:
        _ = EntryGraph.read("app.js", {"app.js": ManifestEntry("app.1.js")}, "the entry points")

    assert caught.value.alternatives == ()


@pytest.mark.parametrize(
    ("path", "stylesheet"),
    [("a.css", True), ("src/app.SCSS", True), ("src/app.less", True), ("a.js", False)],
)
def test_a_stylesheet_is_told_by_its_extension(path: str, stylesheet: bool) -> None:
    assert is_stylesheet(path) is stylesheet
