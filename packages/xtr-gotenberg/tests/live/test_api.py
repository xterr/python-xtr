"""Gotenberg's own routes: the release the server runs, and its health.

This module runs first, and its first test is the one that fails — not skips — when
GOTENBERG_URL names no running server, saying the connection was refused.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.live.marks import LIVE
from xtr_gotenberg.value_object import Version

if TYPE_CHECKING:
    from xtr_gotenberg import GotenbergInterface

pytestmark = list(LIVE)


async def test_the_server_runs_the_pinned_gotenberg_release(gotenberg: GotenbergInterface) -> None:
    assert await gotenberg.version() == Version(9, 14, 0)


async def test_the_server_reports_itself_up(gotenberg: GotenbergInterface) -> None:
    assert (await gotenberg.health()).up
