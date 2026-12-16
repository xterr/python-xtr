from __future__ import annotations

import pytest

from xtr_gotenberg.value_object.version import Version
from xtr_gotenberg.version import StaticVersionFetcher, VersionFetcherInterface


def test_it_is_a_version_fetcher() -> None:
    assert isinstance(StaticVersionFetcher(Version.parse("9.14.0")), VersionFetcherInterface)


@pytest.mark.anyio
async def test_it_hands_back_the_version_it_was_given() -> None:
    fetcher = StaticVersionFetcher(Version.parse("9.13.1"))

    assert await fetcher.get() == Version.parse("9.13.1")
