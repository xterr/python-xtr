from __future__ import annotations

import pytest
from xtr_clock import MockClock

from tests.support.sockets import closed_port, listening
from xtr_asset import InvalidArgumentError
from xtr_asset.entry import DevServer

pytestmark = pytest.mark.anyio


def _dev_server(port: int, clock: MockClock | None = None) -> DevServer:
    return DevServer(
        f"http://127.0.0.1:{port}", "/build", probe_enabled=True, clock=clock or MockClock()
    )


async def test_a_dev_server_accepting_connections_is_running() -> None:
    async with listening() as port:
        running = await _dev_server(port).running()

    assert running is True


async def test_a_dev_server_refusing_connections_is_not_running() -> None:
    assert await _dev_server(await closed_port()).running() is False


async def test_a_dev_server_never_answering_is_not_running() -> None:
    # An address reserved for documentation: nothing answers, so the probe gives up.
    dev_server = DevServer("http://192.0.2.1:5173", "", probe_enabled=True, clock=MockClock())

    assert await dev_server.running() is False


async def test_without_the_probe_it_is_taken_as_running() -> None:
    dev_server = DevServer(
        f"http://127.0.0.1:{await closed_port()}", "", probe_enabled=False, clock=MockClock()
    )

    assert await dev_server.running() is True


async def test_an_answer_is_kept_for_two_seconds() -> None:
    clock = MockClock()
    async with listening() as port:
        dev_server = _dev_server(port, clock)
        _ = await dev_server.running()
    clock.sleep(1.9)

    assert await dev_server.running() is True


async def test_after_two_seconds_it_is_asked_again() -> None:
    clock = MockClock()
    async with listening() as port:
        dev_server = _dev_server(port, clock)
        _ = await dev_server.running()
    clock.sleep(2)

    assert await dev_server.running() is False


def test_its_origin_is_the_one_given() -> None:
    dev_server = DevServer("http://localhost:5173", "/build", probe_enabled=True, clock=MockClock())

    assert dev_server.origin == "http://localhost:5173"


@pytest.mark.parametrize("url_prefix", ["/build", "build", "/build/"])
def test_a_url_is_under_the_url_prefix_at_its_origin(url_prefix: str) -> None:
    dev_server = DevServer(
        "http://localhost:5173", url_prefix, probe_enabled=True, clock=MockClock()
    )

    assert dev_server.url("@vite/client") == "http://localhost:5173/build/@vite/client"


@pytest.mark.parametrize("url_prefix", ["", "/"])
def test_without_a_url_prefix_a_url_is_at_the_root_of_its_origin(url_prefix: str) -> None:
    dev_server = DevServer(
        "http://localhost:5173", url_prefix, probe_enabled=True, clock=MockClock()
    )

    assert dev_server.url("src/main.ts") == "http://localhost:5173/src/main.ts"


@pytest.mark.parametrize(
    "origin",
    [
        "localhost:5173",
        "ftp://localhost:5173",
        "http://",
        "http://localhost:5173/build",
        "http://localhost:5173?x",
        "http://localhost:99999",
    ],
)
def test_an_origin_naming_no_reachable_http_server_is_refused(origin: str) -> None:
    with pytest.raises(InvalidArgumentError, match="origin"):
        _ = DevServer(origin, "", probe_enabled=True, clock=MockClock())
