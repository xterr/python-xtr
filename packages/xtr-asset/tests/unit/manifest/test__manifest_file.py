from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import TYPE_CHECKING, cast, override

import pytest

from xtr_asset import AssetNotFoundError, ManifestEntry, ManifestError
from xtr_asset.manifest._manifest_file import ManifestFile

if TYPE_CHECKING:
    from collections.abc import MutableMapping

pytestmark = pytest.mark.anyio


class _FlatParser:
    """Reads ``{key: file}`` documents, counting how many it was handed."""

    def __init__(self) -> None:
        self.calls: int = 0

    def __call__(self, path: Path, document: object) -> dict[str, ManifestEntry]:
        self.calls += 1
        files = cast("dict[str, str]", document)
        return {key: ManifestEntry(file=file) for key, file in files.items()}


_REBUILT = json.dumps({"app.js": "app-rebuilt-later.js"}).encode()


class _RewrittenOnRead(Path):
    """A manifest a build rewrites the moment after its first read, before anything else."""

    @override
    def read_bytes(self) -> bytes:
        content = super().read_bytes()
        if content != _REBUILT:
            _ = self.write_bytes(_REBUILT)
        return content


def _write(path: Path, files: dict[str, str]) -> Path:
    _ = path.write_text(json.dumps(files), encoding="utf-8")
    return path


def _keys(manifest: Path, *keys: str) -> ManifestFile:
    return ManifestFile(
        manifest,
        reload=False,
        parse=lambda path, document: {key: ManifestEntry(file=key) for key in keys},
    )


@pytest.fixture
def manifest(tmp_path: Path) -> Path:
    return _write(tmp_path / "manifest.json", {"app.js": "app-1.js"})


async def test_nothing_is_read_before_the_first_lookup(tmp_path: Path) -> None:
    parser = _FlatParser()

    _ = ManifestFile(tmp_path / "not-built-yet.json", reload=False, parse=parser)

    assert parser.calls == 0


async def test_a_lookup_reads_the_entries_the_file_holds(manifest: Path) -> None:
    entries = await ManifestFile(manifest, reload=False, parse=_FlatParser()).entries()

    assert entries == {"app.js": ManifestEntry(file="app-1.js")}


async def test_a_missing_file_raises_naming_it_and_asking_for_a_build(tmp_path: Path) -> None:
    missing = tmp_path / "not-built-yet.json"

    with pytest.raises(ManifestError, match="build the assets first") as raised:
        _ = await ManifestFile(missing, reload=False, parse=_FlatParser()).entries()

    assert raised.value.path == missing


@pytest.mark.parametrize("content", [b'{"app.js": ', b"\x80"], ids=["truncated", "not-utf-8"])
async def test_a_file_that_is_not_json_raises_naming_it(tmp_path: Path, content: bytes) -> None:
    broken = tmp_path / "manifest.json"
    _ = broken.write_bytes(content)

    with pytest.raises(ManifestError, match="not valid JSON") as raised:
        _ = await ManifestFile(broken, reload=False, parse=_FlatParser()).entries()

    assert raised.value.path == broken


async def test_without_reload_a_rebuilt_file_is_not_read_again(manifest: Path) -> None:
    file = ManifestFile(manifest, reload=False, parse=_FlatParser())
    _ = await file.entries()
    _ = _write(manifest, {"app.js": "app-rebuilt.js"})

    entries = await file.entries()

    assert entries["app.js"].file == "app-1.js"


async def test_with_reload_a_rebuilt_file_is_read_again(manifest: Path) -> None:
    file = ManifestFile(manifest, reload=True, parse=_FlatParser())
    _ = await file.entries()
    _ = _write(manifest, {"app.js": "app-rebuilt.js"})

    entries = await file.entries()

    assert entries["app.js"].file == "app-rebuilt.js"


async def test_with_reload_an_unchanged_file_is_not_parsed_again(manifest: Path) -> None:
    parser = _FlatParser()
    file = ManifestFile(manifest, reload=True, parse=parser)
    _ = await file.entries()

    _ = await file.entries()

    assert parser.calls == 1


async def test_with_reload_a_file_removed_since_the_last_read_raises(manifest: Path) -> None:
    file = ManifestFile(manifest, reload=True, parse=_FlatParser())
    _ = await file.entries()
    await asyncio.to_thread(manifest.unlink)

    with pytest.raises(ManifestError, match="build the assets first"):
        _ = await file.entries()


async def test_a_failed_read_is_tried_again_at_the_next_lookup(tmp_path: Path) -> None:
    path = tmp_path / "manifest.json"
    file = ManifestFile(path, reload=False, parse=_FlatParser())
    with pytest.raises(ManifestError):
        _ = await file.entries()
    _ = _write(path, {"app.js": "app-1.js"})

    entries = await file.entries()

    assert entries["app.js"].file == "app-1.js"


async def test_with_reload_a_write_landing_right_after_a_read_is_picked_up_next(
    tmp_path: Path,
) -> None:
    path = _write(_RewrittenOnRead(tmp_path / "manifest.json"), {"app.js": "app-1.js"})
    file = ManifestFile(path, reload=True, parse=_FlatParser())
    _ = await file.entries()

    entries = await file.entries()

    assert entries["app.js"].file == "app-rebuilt-later.js"


async def test_the_entries_handed_out_cannot_be_changed(manifest: Path) -> None:
    entries = await ManifestFile(manifest, reload=False, parse=_FlatParser()).entries()

    with pytest.raises(TypeError):
        cast("MutableMapping[str, ManifestEntry]", entries)["app.js"] = ManifestEntry(file="x.js")


async def test_an_entry_is_found_under_its_name(manifest: Path) -> None:
    entry = await ManifestFile(manifest, reload=False, parse=_FlatParser()).entry("app.js")

    assert entry == ManifestEntry(file="app-1.js")


async def test_an_unknown_name_raises_naming_the_manifest(manifest: Path) -> None:
    with pytest.raises(AssetNotFoundError) as raised:
        _ = await ManifestFile(manifest, reload=False, parse=_FlatParser()).entry("admin.css")

    assert (raised.value.name, raised.value.source) == (
        "admin.css",
        f'the manifest "{manifest}"',
    )


async def test_an_unknown_name_with_nothing_close_suggests_nothing(manifest: Path) -> None:
    with pytest.raises(AssetNotFoundError) as raised:
        _ = await _keys(manifest, "src/main.ts").entry("favicon.ico")

    assert raised.value.alternatives == ()


async def test_close_names_are_suggested_best_first_then_names_containing_the_one_asked(
    manifest: Path,
) -> None:
    file = _keys(manifest, "assets/app.js", "ap.js", "vendor/legacy/app.js", "z.css")

    with pytest.raises(AssetNotFoundError) as raised:
        _ = await file.entry("app.js")

    assert raised.value.alternatives == ("ap.js", "assets/app.js", "vendor/legacy/app.js")


async def test_at_most_five_close_names_are_suggested(manifest: Path) -> None:
    file = _keys(manifest, *(f"a{number}.js" for number in range(1, 10)))

    with pytest.raises(AssetNotFoundError) as raised:
        _ = await file.entry("a0.js")

    assert len(raised.value.alternatives) == 5


async def test_files_are_the_built_file_css_and_assets_of_every_entry(manifest: Path) -> None:
    entries = {
        "src/main.ts": ManifestEntry(
            file="assets/main-A1.js",
            css=("assets/main-A1.css",),
            assets=("assets/logo-E5.svg",),
            imports=("_shared-B2.js",),
            dynamic_imports=("src/lazy.ts",),
        ),
        "_shared-B2.js": ManifestEntry(file="assets/shared-B2.js", css=("assets/main-A1.css",)),
    }
    file = ManifestFile(manifest, reload=False, parse=lambda path, document: entries)

    files = await file.files()

    assert files == {
        "assets/main-A1.js",
        "assets/main-A1.css",
        "assets/logo-E5.svg",
        "assets/shared-B2.js",
    }
