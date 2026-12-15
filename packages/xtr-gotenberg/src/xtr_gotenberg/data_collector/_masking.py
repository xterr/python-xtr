"""Credentials, kept out of what the panel stores about a call to Gotenberg.

A builder sends a password, a cookie, a header a page or a webhook is reached with, as a form
field or a header — some of them inside a JSON value, as a stage's password is inside
``stages`` and a download's headers inside ``downloadFrom``. Each is kept as :data:`MASK`,
however deep, and a file only ever by its name. A URL — of a page, a download, a webhook —
may carry a password too, written in it as ``user:password@``: that password is masked
wherever the URL is, and the rest of the URL kept.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Final, assert_never, cast
from urllib.parse import urlsplit

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_client_contracts import MultipartFile

__all__ = ["MASK", "masked_fields", "masked_headers"]

MASK: Final = "******"
"""What a credential is kept as."""

# A name holding one of these words names a credential, whatever else it says.
_WORDS: Final = ("password", "passwd", "secret", "token", "api_key", "apikey")
# What carries a credential under a name of its own: the cookies and headers a page is loaded
# with, the key a PDF is signed with, and the headers of a webhook or of a request.
_NAMES: Final = frozenset(
    {
        "cookies",
        "extrahttpheaders",
        "key",
        "gotenberg-webhook-extra-http-headers",
        "authorization",
        "proxy-authorization",
        "cookie",
        "x-api-key",
    }
)


def masked_fields(body: Mapping[str, str | tuple[MultipartFile, ...]]) -> dict[str, object]:
    """Return each form field as the panel shows it, in the order it was sent.

    A file is shown by its name; a list or an object sent as JSON, parsed, with every
    credential in it masked; any other text as it was sent, or masked when its field names a
    credential. The password of a URL is masked wherever the URL is.
    """
    return {name: _shown(name, value) for name, value in body.items()}


def masked_headers(headers: Mapping[str, str]) -> list[str]:
    """Return each header as a ``Name: value`` line, its value masked when it is a credential.

    The password of a URL a header holds — a webhook's — is masked, the rest of it kept.
    """
    return [
        f"{name}: {MASK if _sensitive(name) else _without_password(value)}"
        for name, value in headers.items()
    ]


def _shown(name: str, value: str | tuple[MultipartFile, ...]) -> object:
    match value:
        case tuple():
            return [file.filename for file in value]
        case str() if _sensitive(name):
            return MASK
        case str():
            return _parsed(value)
        case _:  # pragma: no cover -- exhaustive over what a form field holds
            assert_never(value)


def _parsed(text: str) -> object:
    """Return ``text`` parsed when it is a JSON list or object, its credentials masked."""
    try:
        parsed = cast("object", json.loads(text))
    except ValueError:
        return _without_password(text)
    # JSON text, a number, a boolean or null is shown as it was sent.
    if parsed is None or isinstance(parsed, str | int | float):
        return _without_password(text)
    return _masked(parsed)


def _masked(value: object) -> object:
    """Return ``value`` with every entry named like a credential masked, however deep."""
    match value:
        case dict():
            entries = cast("dict[str, object]", value)
            return {
                key: MASK if _sensitive(key) else _masked(item) for key, item in entries.items()
            }
        case list():
            return [_masked(item) for item in cast("list[object]", value)]
        case str():
            return _without_password(value)
        case _:
            # A JSON number, boolean or null names nothing, so holds nothing to mask.
            return value


def _without_password(text: str) -> str:
    """Return ``text`` with the password of the URL it is masked; any other text as it is."""
    try:
        parts = urlsplit(text)
    except ValueError:
        # Not a URL anything could be reached at, such as an unclosed IPv6 address.
        return text
    if parts.password is None:
        return text
    # The last "@" ends the user's part, whatever the password holds.
    netloc = parts.netloc
    user, _, host = netloc.rpartition("@")
    return text.replace(netloc, f"{user.partition(':')[0]}:{MASK}@{host}", 1)


def _sensitive(name: str) -> bool:
    lowered = name.lower()
    return lowered in _NAMES or any(word in lowered for word in _WORDS)
