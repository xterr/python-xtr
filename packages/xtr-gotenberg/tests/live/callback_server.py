"""The test process's own HTTP server, which the Gotenberg container calls back.

Chromium, inside the container, loads the pages the URL routes print from it, and Gotenberg
delivers what a webhook receives to it. The container calls the machine running the tests
``host.docker.internal``: Docker Desktop names it so, and on Linux the container is started
with ``--add-host host.docker.internal:host-gateway``.
"""

from __future__ import annotations

import asyncio
import json
import threading
from collections.abc import Mapping
from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import TYPE_CHECKING, Final, cast, final, override

if TYPE_CHECKING:
    from types import TracebackType
    from typing import Self

__all__ = ["CallbackServer", "Delivery"]

_HOST_SEEN_FROM_GOTENBERG: Final = "host.docker.internal"
# On Linux the container reaches the host through Docker's bridge, never through loopback.
_EVERY_INTERFACE: Final = "0.0.0.0"  # noqa: S104 -- the Gotenberg container must reach it
_ANY_FREE_PORT: Final = 0
# Long enough for Chromium to print a page and Gotenberg to call both webhook URLs.
_DELIVERY_TIMEOUT: Final = 60.0


@final
@dataclass(frozen=True, slots=True)
class Delivery:
    """One request Gotenberg sent to a webhook URL."""

    method: str
    path: str
    headers: Mapping[str, str]
    """Each header, its name lower-cased."""
    body: bytes

    def json(self) -> object:
        """Return the body read as JSON, as Gotenberg posts an event."""
        return cast("object", json.loads(self.body))


@final
class CallbackServer:
    """Serves pages to Chromium and keeps every request Gotenberg sends to a webhook.

    A ``GET`` is answered with the page served under its path, or a 404; any other method is
    a delivery, kept and answered with a 204. It binds a free port, on every interface, when
    it is made, and answers in a thread of its own while it is entered; leaving closes the
    port.
    """

    __slots__ = ("_deliveries", "_pages", "_received", "_server", "_thread")

    def __init__(self, pages: Mapping[str, bytes]) -> None:
        """Serve ``pages``, each HTML page under its path, such as ``/page.html``."""
        self._pages = dict(pages)
        self._deliveries: list[Delivery] = []
        self._received = threading.Condition()
        self._server = ThreadingHTTPServer((_EVERY_INTERFACE, _ANY_FREE_PORT), _handler(self))
        self._server.daemon_threads = True
        self._thread = threading.Thread(
            target=self._server.serve_forever, name="xtr-gotenberg-callbacks", daemon=True
        )

    def url(self, path: str) -> str:
        """Return the URL the Gotenberg container reaches ``path`` at."""
        return f"http://{_HOST_SEEN_FROM_GOTENBERG}:{self._server.server_address[1]}{path}"

    async def delivery(self, path: str) -> Delivery:
        """Wait for Gotenberg to send a request to ``path``, and return it.

        Raises:
            AssertionError: When nothing reaches ``path`` in time.
        """
        return await asyncio.to_thread(self._wait_for, path)

    def __enter__(self) -> Self:
        """Start listening."""
        self._thread.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Stop listening, and close the port."""
        del exc_type, exc, traceback
        self._server.shutdown()
        self._server.server_close()
        self._thread.join()

    def page(self, path: str) -> bytes | None:
        """Return the page served under ``path``, if any."""
        return self._pages.get(path)

    def keep(self, delivery: Delivery) -> None:
        """Keep ``delivery``, waking whoever waits for it."""
        with self._received:
            self._deliveries.append(delivery)
            self._received.notify_all()

    def _wait_for(self, path: str) -> Delivery:
        with self._received:
            arrived = self._received.wait_for(
                lambda: any(delivery.path == path for delivery in self._deliveries),
                _DELIVERY_TIMEOUT,
            )
            if not arrived:
                raise AssertionError(f"Gotenberg sent nothing to {path} in {_DELIVERY_TIMEOUT}s")
            return next(delivery for delivery in self._deliveries if delivery.path == path)


def _handler(server: CallbackServer) -> type[BaseHTTPRequestHandler]:
    """Return the request handler answering on behalf of ``server``."""

    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            page = server.page(self.path)
            if page is None:
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            _ = self.wfile.write(page)

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            server.keep(
                Delivery(
                    self.command,
                    self.path,
                    {name.lower(): value for name, value in self.headers.items()},
                    self.rfile.read(length),
                )
            )
            self.send_response(HTTPStatus.NO_CONTENT)
            self.end_headers()

        def do_PUT(self) -> None:
            self.do_POST()

        def do_PATCH(self) -> None:
            self.do_POST()

        @override
        def log_message(self, format: str, *args: object) -> None:
            """Log nothing: a test reads what was received, not the server's log."""

    return _Handler
