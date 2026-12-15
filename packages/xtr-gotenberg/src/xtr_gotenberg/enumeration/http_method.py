"""The HTTP methods Gotenberg uploads a webhook result with."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["HttpMethod"]


@unique
class HttpMethod(StrEnum):
    """The HTTP method Gotenberg uploads the result of a webhook request with.

    Sent in the ``Gotenberg-Webhook-Method`` header; Gotenberg takes no other method there, and
    uploads with ``POST`` when the header is left out.
    """

    POST = "POST"
    PATCH = "PATCH"
    PUT = "PUT"
