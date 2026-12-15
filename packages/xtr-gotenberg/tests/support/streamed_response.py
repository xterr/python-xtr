"""Answers as a Gotenberg client hands them over: the head in, the body read once."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_http_client import MockResponse

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

__all__ = ["is_let_go_of", "streamed"]

_ROUTE = "http://gotenberg.test/forms/pdf/merge"


def streamed(
    body: bytes | Iterable[bytes] = b"%PDF-1.7",
    headers: Mapping[str, str] | None = None,
    status: int = 200,
) -> MockResponse:
    """An answer of Gotenberg's whose body is kept nowhere, as the client asks for it.

    Args:
        body: The file, whole or a piece at a time.
        headers: The headers Gotenberg answered with.
        status: The status it answered with.
    """
    script = {"http_code": status, "response_headers": dict(headers or {})}

    return MockResponse(body, script).issue("POST", _ROUTE, {"buffer": False})


def is_let_go_of(response: MockResponse) -> bool:
    """Tell whether the body of ``response`` was closed, which frees its connection."""
    return not response.get_body().is_readable()
