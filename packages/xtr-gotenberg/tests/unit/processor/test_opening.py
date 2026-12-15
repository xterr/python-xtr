from __future__ import annotations

import asyncio
import threading
from typing import IO, TYPE_CHECKING

import pytest

from xtr_gotenberg.processor._opening import opened_in_thread

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


async def test_it_hands_back_the_file_that_was_opened(tmp_path: Path) -> None:
    file = await opened_in_thread(lambda: (tmp_path / "report.pdf").open("xb"))

    with file:
        assert (file.name, file.closed) == (str(tmp_path / "report.pdf"), False)


async def test_the_file_is_opened_away_from_the_event_loop(tmp_path: Path) -> None:
    threads: list[int] = []

    def open_file() -> IO[bytes]:
        threads.append(threading.get_ident())
        return (tmp_path / "report.pdf").open("xb")

    (await opened_in_thread(open_file)).close()

    assert threads != [threading.get_ident()]


async def test_a_file_that_cannot_be_opened_is_reported_as_the_system_refused_it(
    tmp_path: Path,
) -> None:
    with pytest.raises(FileNotFoundError):
        _ = await opened_in_thread(lambda: (tmp_path / "missing" / "report.pdf").open("xb"))


async def test_a_file_opened_after_its_caller_was_cancelled_is_closed(tmp_path: Path) -> None:
    opening, may_open = threading.Event(), threading.Event()
    files: list[IO[bytes]] = []

    def open_file() -> IO[bytes]:
        _ = opening.set()
        _ = may_open.wait()
        files.append((tmp_path / "report.pdf").open("xb"))
        return files[-1]

    waiting = asyncio.ensure_future(opened_in_thread(open_file))
    _ = await asyncio.to_thread(opening.wait)

    # The thread is past the point where it could be told to stop: it opens the file
    # whether or not anyone still waits for it.
    _ = waiting.cancel()
    may_open.set()

    with pytest.raises(asyncio.CancelledError):
        _ = await waiting
    assert [file.closed for file in files] == [True]


async def test_being_cancelled_while_a_file_cannot_be_opened_is_being_cancelled(
    tmp_path: Path,
) -> None:
    opening, may_open = threading.Event(), threading.Event()

    def open_file() -> IO[bytes]:
        _ = opening.set()
        _ = may_open.wait()
        return (tmp_path / "missing" / "report.pdf").open("xb")

    waiting = asyncio.ensure_future(opened_in_thread(open_file))
    _ = await asyncio.to_thread(opening.wait)

    _ = waiting.cancel()
    may_open.set()

    with pytest.raises(asyncio.CancelledError):
        _ = await waiting
