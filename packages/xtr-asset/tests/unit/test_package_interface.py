from __future__ import annotations

import pytest
from xtr_storage import InMemoryAdapter, Storage

from xtr_asset import (
    EmptyVersionStrategy,
    NullContext,
    Package,
    PackageInterface,
    PathPackage,
    StoragePackage,
    UrlPackage,
)


@pytest.mark.parametrize(
    "package",
    [
        Package(EmptyVersionStrategy()),
        PathPackage("/build", EmptyVersionStrategy(), NullContext("", secure=False)),
        UrlPackage(
            ["https://cdn.example.com"], EmptyVersionStrategy(), NullContext("", secure=False)
        ),
        StoragePackage(Storage(InMemoryAdapter()), EmptyVersionStrategy()),
    ],
    ids=["plain", "path", "url", "storage"],
)
def test_every_package_is_recognised_as_a_package(package: object) -> None:
    assert isinstance(package, PackageInterface)


def test_an_object_that_cannot_address_an_asset_is_not_a_package() -> None:
    assert not isinstance(object(), PackageInterface)
