from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

import pytest

from tests.support.manifests import VITE_MANIFEST
from xtr_asset import AssetNotFoundError, ManifestEntry, ManifestError, ViteManifest

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


def _write(path: Path, document: object) -> Path:
    _ = path.write_text(json.dumps(document), encoding="utf-8")
    return path


async def test_an_entry_point_carries_everything_the_build_wrote_for_it() -> None:
    entry = await ViteManifest(VITE_MANIFEST, reload=False).entry("src/main.ts")

    assert entry == ManifestEntry(
        file="assets/main-A1.js",
        css=("assets/main-A1.css",),
        imports=("_shared-B2.js",),
        dynamic_imports=("src/lazy.ts",),
        assets=(),
        is_entry=True,
        integrity="sha384-TEST",
        src="src/main.ts",
    )


async def test_a_shared_chunk_carries_its_css_and_the_chunks_it_imports() -> None:
    entry = await ViteManifest(VITE_MANIFEST, reload=False).entry("_shared-B2.js")

    assert entry == ManifestEntry(
        file="assets/shared-B2.js", css=("assets/shared-B2.css",), imports=("_vendor-C3.js",)
    )


async def test_a_lazily_loaded_chunk_is_not_an_entry_point() -> None:
    entry = await ViteManifest(VITE_MANIFEST, reload=False).entry("src/lazy.ts")

    assert (entry.file, entry.is_entry) == ("assets/lazy-D4.js", False)


async def test_a_chunk_carries_the_assets_it_imports(tmp_path: Path) -> None:
    path = _write(
        tmp_path / "manifest.json",
        {"src/main.ts": {"file": "assets/main.js", "assets": ["assets/logo.svg"]}},
    )

    entry = await ViteManifest(path, reload=False).entry("src/main.ts")

    assert entry.assets == ("assets/logo.svg",)


async def test_fields_it_does_not_know_and_explicit_nulls_are_left_out(tmp_path: Path) -> None:
    path = _write(
        tmp_path / "manifest.json",
        {"src/w.ts": {"file": "w.js", "isWorker": True, "names": ["w"], "css": None, "src": None}},
    )

    entry = await ViteManifest(path, reload=False).entry("src/w.ts")

    assert entry == ManifestEntry(file="w.js")


async def test_every_key_of_the_manifest_is_an_entry() -> None:
    entries = await ViteManifest(VITE_MANIFEST, reload=False).entries()

    assert set(entries) == {
        "_shared-B2.js",
        "_vendor-C3.js",
        "src/lazy.ts",
        "src/logo.svg",
        "src/main.ts",
        "src/style.css",
    }


async def test_files_are_every_file_the_build_wrote() -> None:
    files = await ViteManifest(VITE_MANIFEST, reload=False).files()

    assert files == {
        "assets/main-A1.js",
        "assets/main-A1.css",
        "assets/shared-B2.js",
        "assets/shared-B2.css",
        "assets/vendor-C3.js",
        "assets/lazy-D4.js",
        "assets/logo-E5.svg",
        "assets/style-F6.css",
    }


async def test_a_misspelt_name_raises_suggesting_the_entry_meant() -> None:
    with pytest.raises(AssetNotFoundError, match=re.escape('"src/main.ts"')):
        _ = await ViteManifest(VITE_MANIFEST, reload=False).entry("src/mian.ts")


async def test_with_reload_a_rebuilt_manifest_is_read_again(tmp_path: Path) -> None:
    path = _write(tmp_path / "manifest.json", {"src/main.ts": {"file": "assets/main-A1.js"}})
    manifest = ViteManifest(path, reload=True)
    _ = await manifest.entries()
    _ = _write(path, {"src/main.ts": {"file": "assets/main-Z9999.js"}})

    entry = await manifest.entry("src/main.ts")

    assert entry.file == "assets/main-Z9999.js"


async def test_without_reload_a_rebuilt_manifest_is_not_read_again(tmp_path: Path) -> None:
    path = _write(tmp_path / "manifest.json", {"src/main.ts": {"file": "assets/main-A1.js"}})
    manifest = ViteManifest(path, reload=False)
    _ = await manifest.entries()
    _ = _write(path, {"src/main.ts": {"file": "assets/main-Z9999.js"}})

    entry = await manifest.entry("src/main.ts")

    assert entry.file == "assets/main-A1.js"


@pytest.mark.parametrize(
    ("document", "problem"),
    [
        (["src/main.ts"], "not a JSON object"),
        ({"src/main.ts": "assets/main.js"}, '"src/main.ts" is not a JSON object'),
        ({"src/main.ts": {}}, 'the "file" of "src/main.ts" is not a string'),
        ({"src/main.ts": {"file": 1}}, 'the "file" of "src/main.ts" is not a string'),
        (
            {"src/main.ts": {"file": "m.js", "css": "m.css"}},
            'the "css" of "src/main.ts" is not a list of strings',
        ),
        (
            {"src/main.ts": {"file": "m.js", "imports": [1]}},
            'the "imports" of "src/main.ts" is not a list of strings',
        ),
        (
            {"src/main.ts": {"file": "m.js", "isEntry": "yes"}},
            'the "isEntry" of "src/main.ts" is not true or false',
        ),
        (
            {"src/main.ts": {"file": "m.js", "integrity": 1}},
            'the "integrity" of "src/main.ts" is not a string',
        ),
    ],
    ids=[
        "not-an-object",
        "chunk-not-an-object",
        "no-file",
        "file-not-a-string",
        "css-not-a-list",
        "imports-not-strings",
        "is-entry-not-a-boolean",
        "integrity-not-a-string",
    ],
)
async def test_a_document_of_the_wrong_shape_raises_naming_the_manifest_and_the_problem(
    tmp_path: Path, document: object, problem: str
) -> None:
    path = _write(tmp_path / "manifest.json", document)

    with pytest.raises(ManifestError) as raised:
        _ = await ViteManifest(path, reload=False).entries()

    assert raised.value.path == path
    assert problem in raised.value.reason
