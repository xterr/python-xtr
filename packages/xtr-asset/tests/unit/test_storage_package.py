from __future__ import annotations

import pytest
from xtr_storage import InMemoryAdapter, PrefixPublicUrlGenerator, Storage

from tests.support.manifests import FLAT_MANIFEST
from xtr_asset import FlatManifest, ManifestVersionStrategy, StaticVersionStrategy, StoragePackage

pytestmark = pytest.mark.anyio


def _storage() -> Storage:
    return Storage(
        InMemoryAdapter(),
        public_url_generator=PrefixPublicUrlGenerator("https://files.example.com/"),
    )


def _package() -> StoragePackage:
    strategy = ManifestVersionStrategy(FlatManifest(FLAT_MANIFEST, reload=False))
    return StoragePackage(_storage(), strategy)


async def test_a_path_is_versioned_and_addressed_by_the_storage() -> None:
    url = await _package().url("images/logo.png")

    assert url == "https://files.example.com/images/logo.9f2c.png"


@pytest.mark.parametrize("path", ["https://other.example.com/logo.png", "data:,x", "mailto:a@b.c"])
async def test_an_absolute_url_passes_through_unversioned(path: str) -> None:
    url = await _package().url(path)

    assert url == path


async def test_an_absolute_version_is_returned_as_is() -> None:
    strategy = StaticVersionStrategy("v1", version_format="https://other.example.com/{path}")

    url = await StoragePackage(_storage(), strategy).url("logo.png")

    assert url == "https://other.example.com/logo.png"


async def test_the_version_is_the_one_the_strategy_gives() -> None:
    version = await _package().version("images/logo.png")

    assert version == "images/logo.9f2c.png"


async def test_the_base_url_is_addressed_by_the_storage_but_never_versioned() -> None:
    base_url = await _package().base_url("images/logo.9f2c.png")

    assert base_url == "https://files.example.com/images/logo.9f2c.png"


async def test_the_base_url_of_an_absolute_url_is_the_url() -> None:
    base_url = await _package().base_url("data:,x")

    assert base_url == "data:,x"
