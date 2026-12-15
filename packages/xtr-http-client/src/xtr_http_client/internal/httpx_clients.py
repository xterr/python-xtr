"""The backend clients a request is actually opened on, one per way of connecting."""

from __future__ import annotations

import asyncio
import ssl
import urllib.request
from typing import TYPE_CHECKING, Final, final
from weakref import WeakKeyDictionary

import httpx

from xtr_http_client.exception import InvalidArgumentError

if TYPE_CHECKING:
    from collections.abc import Mapping

    type _Key = tuple[object, ...]

__all__ = ["HttpxClients", "idle_timeout"]

# What `timeout` of `None` means: long enough for a slow server, short enough
# to free the connection. The contract names the number; this is where it is
# turned into one.
_IDLE_TIMEOUT: Final = 60.0

_HTTP_1_1: Final = (None, "1.1")
_HTTP_2: Final = ("2", "2.0")


@final
class HttpxClients:
    """One backend client per set of connection settings, opened when first asked for.

    Two requests can only share a connection pool when they would be happy
    with each other's connections. A proxy, a trust store, a client
    certificate, the protocol version and the deadlines all decide what a
    connection *is*, so each combination of them gets a pool of its own, made
    the first time something asks for it — which is what keeps a client that
    is never used from opening anything.

    The environment's proxy settings are part of that too. The backend reads
    them once, when a pool is made, so they are read here as well and a
    change in them asks for a different pool rather than being ignored.

    ``max_connections`` is the backend's pool-wide ceiling, not a per-host
    one: it counts every connection the pool holds, whichever host each of
    them goes to. A request finding every one of them held waits for one to
    come free for as long as its idle timeout, which the backend applies to
    that wait as it does to a read.

    The event loop is part of what a connection is as well: a connection
    opened on one loop cannot be used from another. Each loop gets pools of
    its own, forgotten with the loop, so a client shared by two
    ``asyncio.run`` calls — or by threads each running a loop — never hands
    one loop's connections to the other.
    """

    __slots__ = ("_clients", "_max_connections")

    def __init__(self, max_connections: int) -> None:
        """Open nothing yet.

        Args:
            max_connections: How many connections one pool may hold at once,
                counted across every host it reaches.
        """
        self._max_connections = max_connections
        self._clients: WeakKeyDictionary[
            asyncio.AbstractEventLoop, dict[_Key, httpx.AsyncClient]
        ] = WeakKeyDictionary()

    @property
    def max_connections(self) -> int:
        """How many connections one pool may hold at once, counted across every host."""
        return self._max_connections

    def for_options(self, options: Mapping[str, object]) -> httpx.AsyncClient:
        """Return the running loop's pool a request made with ``options`` belongs to.

        Args:
            options: The request's options, merged over the client's
                defaults.

        Returns:
            The pool's client.

        Raises:
            InvalidArgumentError: When the HTTP version asked for is not one
                this client can send.
            RuntimeError: When no event loop is running.
        """
        pools = self._clients.setdefault(asyncio.get_running_loop(), {})
        key = _key(options)
        client = pools.get(key)
        if client is None:
            client = _build(options, self._max_connections)
            pools[key] = client

        return client

    async def aclose(self) -> None:
        """Close the running loop's pools, and with them every connection they hold.

        Another loop's pools are left alone: closing them needs that loop, and
        they are forgotten with it.
        """
        clients = list(self._clients.pop(asyncio.get_running_loop(), {}).values())

        for client in clients:
            await client.aclose()


def _key(options: Mapping[str, object]) -> _Key:
    """What makes two requests able to share a pool."""
    return (
        options.get("proxy"),
        options.get("verify_peer"),
        options.get("verify_host"),
        options.get("cafile"),
        options.get("capath"),
        options.get("local_cert"),
        options.get("local_pk"),
        options.get("passphrase"),
        _wants_http2(options.get("http_version")),
        options.get("timeout"),
        options.get("max_connect_duration"),
        tuple(sorted(urllib.request.getproxies().items())),
    )


def idle_timeout(options: Mapping[str, object]) -> float:
    """How long, in seconds, a request made with ``options`` may go quiet for.

    The pool a request goes through waits this long for a connection to come
    free, too: the backend's one timeout covers that wait as it does a read.

    Args:
        options: The request's options, merged over the client's defaults.

    Returns:
        The ``timeout`` asked for, or what leaving it out means.
    """
    timeout = options.get("timeout")

    return float(timeout) if isinstance(timeout, (int, float)) else _IDLE_TIMEOUT


def _build(options: Mapping[str, object], max_connections: int) -> httpx.AsyncClient:
    """Open the pool ``options`` asks for."""
    proxy = options.get("proxy")
    connect = options.get("max_connect_duration")

    try:
        return httpx.AsyncClient(
            trust_env=True,
            follow_redirects=False,
            http2=_wants_http2(options.get("http_version")),
            limits=httpx.Limits(max_connections=max_connections),
            timeout=httpx.Timeout(
                idle_timeout(options),
                connect=float(connect) if isinstance(connect, (int, float)) and connect else None,
            ),
            proxy=str(proxy) if proxy else None,
            verify=_verification(options),
        )
    except ImportError as error:
        # The HTTP/2 framing is an optional install, and asking for a version
        # that was never installed is an argument this client cannot honour.
        raise InvalidArgumentError(
            'Option "http_version" of "2" needs the "http2" extra: install xtr-http-client[http2].'
        ) from error


def _wants_http2(version: object) -> bool:
    """Whether ``version`` asks for HTTP/2.

    Raises:
        InvalidArgumentError: When it asks for a version this client cannot
            send. HTTP/1.0 is one of them: nothing here can be made to leave
            out what 1.1 added.
    """
    if version in _HTTP_1_1:
        return False
    if version in _HTTP_2:
        return True

    raise InvalidArgumentError(
        f'Invalid HTTP version "{version}", only "1.1" and "2" can be asked for.'
    )


def _verification(options: Mapping[str, object]) -> ssl.SSLContext | bool:
    """How the peer's certificate is to be checked, as the backend takes it.

    ``True`` and ``False`` are the two plain answers — check with the
    platform's trust store, or check nothing. Anything in between is a
    context, because that is the only place another trust store, a client
    certificate or a name that is not to be matched can be said.
    """
    if not options.get("verify_peer", True):
        return False

    verify_host = bool(options.get("verify_host", True))
    cafile = _text(options.get("cafile"))
    capath = _text(options.get("capath"))
    local_cert = _text(options.get("local_cert"))

    if verify_host and cafile is None and capath is None and local_cert is None:
        return True

    context = ssl.create_default_context(cafile=cafile, capath=capath)
    # Order matters: the hostname check cannot be turned off while the
    # certificate is still being verified against a name.
    context.check_hostname = verify_host
    context.verify_mode = ssl.CERT_REQUIRED

    if local_cert is not None:
        context.load_cert_chain(
            local_cert,
            _text(options.get("local_pk")),
            _text(options.get("passphrase")),
        )

    return context


def _text(value: object) -> str | None:
    """``value`` as text, or ``None`` when it was left out."""
    return value if isinstance(value, str) else None
