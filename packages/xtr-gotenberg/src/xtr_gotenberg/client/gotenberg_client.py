"""The Gotenberg client that sends through an HTTP client."""

from __future__ import annotations

import secrets
from http import HTTPStatus
from typing import TYPE_CHECKING, Final, Unpack, final, override

from xtr_http_client_contracts import InvalidArgumentError

from xtr_gotenberg._url_masking import masked_urls
from xtr_gotenberg.builder._webhook_delivery import (
    WEBHOOK_EVENTS_URL,
    WEBHOOK_EXTRA_HTTP_HEADERS,
    WEBHOOK_URL,
)
from xtr_gotenberg.exception import ClientError, GotenbergRuntimeError
from xtr_gotenberg.value_object.health_status import HealthStatus
from xtr_gotenberg.value_object.version import Version

from .gotenberg_client_interface import GotenbergClientInterface

if TYPE_CHECKING:
    from xtr_http_client_contracts import HttpClientInterface, HttpResponseInterface, RequestOptions

    from xtr_gotenberg.builder.payload import Payload

__all__ = ["GotenbergClient"]

_HEALTH: Final = "health"
_VERSION: Final = "version"
_SUCCESS: Final = range(200, 300)
_MASKED_HEADERS: Final = (WEBHOOK_URL, WEBHOOK_EVENTS_URL, WEBHOOK_EXTRA_HTTP_HEADERS)
# Gotenberg explains a refusal in a line or two; a longer answer is not Gotenberg's to read.
_MESSAGE_LIMIT: Final = 4096


@final
class GotenbergClient(GotenbergClientInterface):
    """Sends what a builder collected to the Gotenberg server an HTTP client reaches.

    Every route is requested relative to the HTTP client's ``base_uri``, so a server
    published under a path prefix is reached under it too. In an application that client is
    the ``gotenberg`` scoped client, whose ``base_uri`` the ``GOTENBERG_DSN`` environment
    variable sets.

    A form is sent as ``multipart/form-data`` even when it holds no file, under a boundary
    picked for each request. Its answer is read once, straight off the network, and neither
    body is kept by a client that traces: a document is passed on, never held. Such a client
    keeps the webhook's URL, its events URL and its extra headers — any of which may carry the
    credential it is reached with — masked whole. An answer outside 2xx is a
    :class:`ClientError` carrying what Gotenberg said, read off the answer before it is let go
    of, any credential a URL in it carries masked.
    """

    __slots__ = ("_http_client",)

    def __init__(self, http_client: HttpClientInterface) -> None:
        """Send through ``http_client``; nothing is requested until a call is made.

        Args:
            http_client: The client whose ``base_uri`` is the Gotenberg server.
        """
        self._http_client = http_client

    @override
    async def call(self, endpoint: str, payload: Payload) -> HttpResponseInterface:
        """Post ``payload`` to ``endpoint`` and return the answer as it starts to arrive.

        Args:
            endpoint: The route, relative to the server's base URI: ``forms/pdf/merge``.
            payload: The form fields, the files and the headers to send.

        Returns:
            The answer, a 2xx whose body is not read yet.

        Raises:
            ClientError: When Gotenberg answers with a status outside 2xx.
            GotenbergRuntimeError: When the HTTP client has no ``base_uri`` to send to.
        """
        # A boundary set by the caller asks the HTTP client for a multipart form whatever it
        # holds, and a form without a file is all a URL conversion sends.
        content_type = f"multipart/form-data; boundary={secrets.token_hex(16)}"
        response = await self._request(
            "POST",
            endpoint,
            body=payload.body,
            headers={**payload.headers, "Content-Type": content_type},
            buffer=False,
            # A webhook's extra headers, and its URLs, may carry the credential it is reached
            # with, under names only Gotenberg knows: a tracing HTTP client is told to keep them
            # masked. The gotenberg panel shows the URLs with only their credential masked.
            extra={"trace_content": False, "trace_masked_headers": _MASKED_HEADERS},
        )
        if response.get_status_code() not in _SUCCESS:
            raise await _refusal(endpoint, response)

        return response

    @override
    async def health(self) -> HealthStatus:
        """Ask the server whether it can make documents.

        Returns:
            The health the server reports — down when it answers 503, which it does while
            an engine is down.

        Raises:
            ClientError: When Gotenberg answers with another status outside 2xx.
            GotenbergRuntimeError: When the HTTP client has no ``base_uri`` to send to.
        """
        response = await self._request("GET", _HEALTH)
        status = response.get_status_code()
        if status not in _SUCCESS and status != HTTPStatus.SERVICE_UNAVAILABLE:
            raise await _refusal(_HEALTH, response)

        async with response:
            return HealthStatus.parse(await response.to_array(throw=False))

    @override
    async def version(self) -> Version:
        """Ask the server which Gotenberg release it runs.

        Returns:
            The release the server reports.

        Raises:
            ClientError: When Gotenberg answers with a status outside 2xx.
            GotenbergRuntimeError: When the HTTP client has no ``base_uri`` to send to.
            VersionCompatibilityError: When what the server answered is not a version.
        """
        response = await self._request("GET", _VERSION)
        if response.get_status_code() not in _SUCCESS:
            raise await _refusal(_VERSION, response)

        async with response:
            # What cannot be decoded is left for the version parser to refuse by name.
            text = (await response.get_content()).decode("utf-8", "replace")

        return Version.parse(text.strip())

    async def _request(
        self,
        method: str,
        endpoint: str,
        **options: Unpack[RequestOptions],
    ) -> HttpResponseInterface:
        """Request ``endpoint``, saying what to configure when it cannot be resolved.

        Raises:
            GotenbergRuntimeError: When the HTTP client has no ``base_uri`` to send to.
        """
        try:
            return await self._http_client.request(method, endpoint, **options)
        except InvalidArgumentError as error:
            if not _names_relative_url(error, endpoint):
                raise
            raise GotenbergRuntimeError(
                f'The HTTP client Gotenberg is reached through has no "base_uri" to send '
                f'"{endpoint}" to: give it the URL of the Gotenberg server. In an application '
                'that is the base_uri of the "gotenberg" scoped HTTP client — or of the one '
                'the gotenberg configuration names in "http_client" — which the GOTENBERG_DSN '
                "environment variable sets."
            ) from error


def _names_relative_url(error: InvalidArgumentError, endpoint: str) -> bool:
    """Tell whether ``error`` is the HTTP client refusing ``endpoint`` for being relative.

    A client without a ``base_uri`` has nothing to resolve a route against, and refuses it
    naming the URL as it was given: ``"forms/pdf/merge"``, or ``"/forms/pdf/merge"`` once read
    as a request URI. A client with one only ever names the absolute URL it resolved, so any
    other refusal — a file part naming no file — is not this one.
    """
    said = str(error)
    return f'"{endpoint}"' in said or f'"/{endpoint}"' in said


async def _refusal(endpoint: str, response: HttpResponseInterface) -> ClientError:
    """Return the error for Gotenberg refusing ``endpoint``, having let go of ``response``.

    Only the start of the answer is read: a refusal fits in it, and an answer far longer —
    a proxy's error page, say — is not worth waiting for. A URL Gotenberg quotes — the one it
    could not download from — is quoted without the credential it may carry, as an error
    message ends up in logs.
    """
    message = bytearray()
    async with response:
        body = response.get_body()
        while len(message) < _MESSAGE_LIMIT and (
            piece := await body.read(_MESSAGE_LIMIT - len(message))
        ):
            message += piece

    said = masked_urls(message.decode("utf-8", "replace").strip())
    status = f'Gotenberg answered "{endpoint}" with HTTP {response.get_status_code()}'
    return ClientError(f"{status}: {said}" if said else f"{status}.")
