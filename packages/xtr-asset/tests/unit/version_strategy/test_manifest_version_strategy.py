from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

import pytest

from tests.support.manifests import VITE_MANIFEST
from xtr_asset import AssetNotFoundError, FlatManifest, ManifestVersionStrategy, ViteManifest

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


@pytest.fixture
def strategy() -> ManifestVersionStrategy:
    return ManifestVersionStrategy(ViteManifest(VITE_MANIFEST, reload=False))


async def test_a_path_becomes_the_file_the_build_wrote_for_it(
    strategy: ManifestVersionStrategy,
) -> None:
    versioned = await strategy.apply_version("src/main.ts")

    assert versioned == "assets/main-A1.js"


async def test_the_version_is_the_file_the_build_wrote(strategy: ManifestVersionStrategy) -> None:
    version = await strategy.version("src/main.ts")

    assert version == "assets/main-A1.js"


async def test_a_fragment_the_manifest_does_not_hold_is_put_back_after_the_file(
    strategy: ManifestVersionStrategy,
) -> None:
    versioned = await strategy.apply_version("src/logo.svg#mark")

    assert versioned == "assets/logo-E5.svg#mark"


async def test_the_version_of_a_path_with_a_fragment_is_the_file_alone(
    strategy: ManifestVersionStrategy,
) -> None:
    version = await strategy.version("src/logo.svg#mark")

    assert version == "assets/logo-E5.svg"


async def test_a_key_holding_the_fragment_is_taken_as_it_is(tmp_path: Path) -> None:
    path = tmp_path / "manifest.json"
    _ = path.write_text(
        json.dumps({"icons.svg": "icons.1.svg", "icons.svg#home": "icons.home.2.svg"}),
        encoding="utf-8",
    )

    strategy = ManifestVersionStrategy(FlatManifest(path, reload=False))

    versioned = await strategy.apply_version("icons.svg#home")

    assert versioned == "icons.home.2.svg"


async def test_an_unknown_path_raises_suggesting_the_one_meant(
    strategy: ManifestVersionStrategy,
) -> None:
    with pytest.raises(AssetNotFoundError, match=re.escape('"src/main.ts"')):
        _ = await strategy.apply_version("src/mian.ts")


async def test_an_unknown_path_with_a_fragment_raises_naming_it_without_the_fragment(
    strategy: ManifestVersionStrategy,
) -> None:
    with pytest.raises(AssetNotFoundError) as raised:
        _ = await strategy.version("src/mian.ts#top")

    assert raised.value.name == "src/mian.ts"
