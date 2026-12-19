from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

import pytest

from tests.support.manifests import FLAT_MANIFEST
from xtr_asset import AssetNotFoundError, FlatManifest, ManifestEntry, ManifestError

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


def _write(path: Path, document: object) -> Path:
    _ = path.write_text(json.dumps(document), encoding="utf-8")
    return path


async def test_a_logical_path_is_an_entry_carrying_only_its_built_file() -> None:
    entry = await FlatManifest(FLAT_MANIFEST, reload=False).entry("images/logo.png")

    assert entry == ManifestEntry(file="images/logo.9f2c.png")


async def test_every_logical_path_is_an_entry() -> None:
    entries = await FlatManifest(FLAT_MANIFEST, reload=False).entries()

    assert set(entries) == {"images/logo.png"}


async def test_files_are_every_built_file() -> None:
    files = await FlatManifest(FLAT_MANIFEST, reload=False).files()

    assert files == {"images/logo.9f2c.png"}


async def test_a_misspelt_path_raises_suggesting_the_one_meant() -> None:
    with pytest.raises(AssetNotFoundError, match=re.escape('"images/logo.png"')):
        _ = await FlatManifest(FLAT_MANIFEST, reload=False).entry("images/logo.pgn")


async def test_with_reload_a_rebuilt_manifest_is_read_again(tmp_path: Path) -> None:
    path = _write(tmp_path / "manifest.json", {"app.css": "app.1.css"})
    manifest = FlatManifest(path, reload=True)
    _ = await manifest.entries()
    _ = _write(path, {"app.css": "app.2222.css"})

    entry = await manifest.entry("app.css")

    assert entry.file == "app.2222.css"


async def test_without_reload_a_rebuilt_manifest_is_not_read_again(tmp_path: Path) -> None:
    path = _write(tmp_path / "manifest.json", {"app.css": "app.1.css"})
    manifest = FlatManifest(path, reload=False)
    _ = await manifest.entries()
    _ = _write(path, {"app.css": "app.2222.css"})

    entry = await manifest.entry("app.css")

    assert entry.file == "app.1.css"


@pytest.mark.parametrize(
    ("document", "problem"),
    [
        (["app.css"], "not a JSON object"),
        ({"app.css": {"file": "app.1.css"}}, '"app.css" is not a string'),
    ],
    ids=["not-an-object", "value-not-a-string"],
)
async def test_a_document_of_the_wrong_shape_raises_naming_the_manifest_and_the_problem(
    tmp_path: Path, document: object, problem: str
) -> None:
    path = _write(tmp_path / "manifest.json", document)

    with pytest.raises(ManifestError) as raised:
        _ = await FlatManifest(path, reload=False).entries()

    assert raised.value.path == path
    assert problem in raised.value.reason
