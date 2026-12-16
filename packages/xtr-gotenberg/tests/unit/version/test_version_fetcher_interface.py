from __future__ import annotations

import pytest

from xtr_gotenberg.value_object.version import Version
from xtr_gotenberg.version import VersionFetcherInterface


class _FixedVersionFetcher:
    """A fetcher written without the interface, which still satisfies it by shape."""

    async def get(self) -> Version:
        return Version.parse("9.14.0")


def test_a_structural_match_satisfies_the_interface() -> None:
    assert isinstance(_FixedVersionFetcher(), VersionFetcherInterface)


def test_a_class_without_get_does_not_satisfy_the_interface() -> None:
    class _WithoutGet:
        pass

    assert not isinstance(_WithoutGet(), VersionFetcherInterface)


@pytest.mark.anyio
async def test_a_fetcher_hands_back_a_version() -> None:
    fetcher: VersionFetcherInterface = _FixedVersionFetcher()

    assert await fetcher.get() == Version.parse("9.14.0")
