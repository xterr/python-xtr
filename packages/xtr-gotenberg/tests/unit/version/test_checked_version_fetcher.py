from __future__ import annotations

import asyncio
from typing import final, override

import pytest
from xtr_logging_contracts import Level

from tests.support.recording_logger import RecordingLogger
from xtr_gotenberg.exception import VersionCompatibilityError
from xtr_gotenberg.value_object.version import Version
from xtr_gotenberg.version import (
    CheckedVersionFetcher,
    StaticVersionFetcher,
    VersionFetcherInterface,
)


@final
class _ScriptedFetcher(VersionFetcherInterface):
    """Answers with each version of its script in turn, then keeps to the last."""

    def __init__(self, *versions: str) -> None:
        self.asked = 0
        self._versions = [Version.parse(version) for version in versions]

    @override
    async def get(self) -> Version:
        self.asked += 1
        return self._versions[min(self.asked, len(self._versions)) - 1]


def _static(version: str) -> StaticVersionFetcher:
    return StaticVersionFetcher(Version.parse(version))


def test_it_is_a_version_fetcher() -> None:
    assert isinstance(CheckedVersionFetcher(_static("9.14.0")), VersionFetcherInterface)


def test_nothing_is_asked_or_checked_when_it_is_made() -> None:
    fetcher = _ScriptedFetcher("8.40.0")
    logger = RecordingLogger()

    _ = CheckedVersionFetcher(fetcher, logger)

    assert (fetcher.asked, logger.records) == (0, [])


@pytest.mark.anyio
async def test_it_hands_back_the_version_the_fetcher_gives() -> None:
    assert await CheckedVersionFetcher(_static("9.14.0")).get() == Version.parse("9.14.0")


@pytest.mark.anyio
async def test_it_asks_the_fetcher_every_time() -> None:
    fetcher = _ScriptedFetcher("9.14.0")
    checked = CheckedVersionFetcher(fetcher)

    _ = await checked.get()
    _ = await checked.get()

    assert fetcher.asked == 2


@pytest.mark.anyio
async def test_a_version_older_than_gotenberg_9_is_refused() -> None:
    with pytest.raises(VersionCompatibilityError, match=r"8\.40\.0"):
        _ = await CheckedVersionFetcher(_static("8.40.0")).get()


@pytest.mark.anyio
async def test_a_refused_version_is_refused_every_time() -> None:
    checked = CheckedVersionFetcher(_static("8.40.0"))

    with pytest.raises(VersionCompatibilityError):
        _ = await checked.get()
    with pytest.raises(VersionCompatibilityError):
        _ = await checked.get()


@pytest.mark.anyio
async def test_a_version_older_than_the_pinned_release_is_reported_as_a_warning() -> None:
    logger = RecordingLogger()

    version = await CheckedVersionFetcher(_static("9.13.0"), logger).get()

    assert version == Version.parse("9.13.0")
    assert logger.records == [(Level.WARNING, {"version": "9.13.0", "pinned": "9.14.0"})]


@pytest.mark.anyio
async def test_a_version_is_reported_once_however_often_it_is_asked_for() -> None:
    logger = RecordingLogger()
    checked = CheckedVersionFetcher(_static("9.13.0"), logger)

    _ = await checked.get()
    _ = await checked.get()
    _ = await checked.get()

    assert len(logger.records) == 1


@pytest.mark.anyio
async def test_callers_asking_at_once_get_one_report() -> None:
    logger = RecordingLogger()
    checked = CheckedVersionFetcher(_static("9.13.0"), logger)

    _ = await asyncio.gather(checked.get(), checked.get(), checked.get())

    assert len(logger.records) == 1


@pytest.mark.anyio
async def test_a_version_the_fetcher_gives_next_is_checked_in_its_turn() -> None:
    logger = RecordingLogger()
    checked = CheckedVersionFetcher(_ScriptedFetcher("9.13.0", "9.12.0"), logger)

    _ = await checked.get()
    _ = await checked.get()
    _ = await checked.get()

    assert [context for _, context in logger.records] == [
        {"version": "9.13.0", "pinned": "9.14.0"},
        {"version": "9.12.0", "pinned": "9.14.0"},
    ]


@pytest.mark.anyio
async def test_the_pinned_release_is_accepted_without_a_word() -> None:
    logger = RecordingLogger()

    _ = await CheckedVersionFetcher(_static("9.14.0"), logger).get()

    assert logger.records == []


@pytest.mark.anyio
async def test_a_dated_version_is_accepted_without_a_logger() -> None:
    assert await CheckedVersionFetcher(_static("9.13.0")).get() == Version.parse("9.13.0")
