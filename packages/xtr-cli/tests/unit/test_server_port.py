from __future__ import annotations

import socket
from typing import cast

import pytest

from xtr_cli.exception import CliError, PortUnavailableError
from xtr_cli.server_port import choose_port


def _occupied() -> tuple[socket.socket, int]:
    holder = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    holder.bind(("127.0.0.1", 0))
    return holder, cast("int", holder.getsockname()[1])


def test_a_forced_free_port_is_returned() -> None:
    holder, port = _occupied()
    holder.close()

    assert choose_port(None, port, None) == port


def test_a_forced_busy_port_is_refused() -> None:
    with _occupied()[0] as holder:
        port = cast("int", holder.getsockname()[1])

        with pytest.raises(PortUnavailableError) as caught:
            _ = choose_port(None, port, None)

    assert str(port) in str(caught.value)
    assert isinstance(caught.value, CliError)


def test_a_preferred_scan_skips_a_busy_port() -> None:
    with _occupied()[0] as holder:
        busy = cast("int", holder.getsockname()[1])

        chosen = choose_port(None, None, busy)

    assert busy < chosen <= busy + 49
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", chosen))


def test_an_exhausted_scan_names_the_range() -> None:
    with _occupied()[0] as holder:
        busy = cast("int", holder.getsockname()[1])

        with pytest.raises(PortUnavailableError) as caught:
            _ = choose_port(None, None, busy, attempts=1)

    assert str(busy) in str(caught.value)


def test_the_host_is_the_one_probed() -> None:
    holder, port = _occupied()
    holder.close()

    assert choose_port("127.0.0.1", port, None) == port


def test_no_port_at_all_is_a_programming_error() -> None:
    with pytest.raises(ValueError, match="forced or a preferred"):
        _ = choose_port(None, None, None)


def test_the_error_carries_the_port_and_the_range() -> None:
    single = PortUnavailableError(8000)
    scanned = PortUnavailableError(8000, 8049)

    assert str(single) == "port 8000 is already in use"
    assert str(scanned) == "no available port from 8000 to 8049"
    assert (single.port, single.last) == (8000, None)
    assert (scanned.port, scanned.last) == (8000, 8049)
