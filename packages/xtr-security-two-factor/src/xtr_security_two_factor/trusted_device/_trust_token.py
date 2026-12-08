"""The two random halves a trusted browser's cookie carries, and the keyed hash of the second.

The cookie is ``selector.validator``: the selector is what the browser is
stored under, the validator what proves the cookie is the one handed out. Both
are random — the cookie claims nothing about whose it is — and only a keyed
hash of the validator is stored, so a copy of the store forges no cookie.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from typing import Final

from xtr_security_two_factor._base64url import decoded_base64url

__all__ = [
    "SELECTOR_BYTES",
    "VALIDATOR_BYTES",
    "cookie_value",
    "draw_selector",
    "draw_validator",
    "keyed_hash",
    "parse_cookie_value",
]

SELECTOR_BYTES: Final = 16
"""How many random bytes the selector is: enough that no two browsers ever share one."""

VALIDATOR_BYTES: Final = 32
"""How many random bytes the validator is: 256 bits nobody guesses."""

#: What separates the two halves; neither half's alphabet carries it.
_SEPARATOR: Final = "."


def draw_selector() -> str:
    """Draw a fresh selector, as the cookie and the store carry it."""
    return _encoded(secrets.token_bytes(SELECTOR_BYTES))


def draw_validator() -> str:
    """Draw a fresh validator, as the cookie carries it."""
    return _encoded(secrets.token_bytes(VALIDATOR_BYTES))


def cookie_value(selector: str, validator: str) -> str:
    """Return the value of the cookie carrying ``selector`` and ``validator``."""
    return f"{selector}{_SEPARATOR}{validator}"


def parse_cookie_value(value: str | None) -> tuple[str, str] | None:
    """Return the selector and the validator ``value`` carries, or ``None`` when it is none.

    A value is read only when both halves are the base64url of exactly the
    bytes this package draws: anything else was not written here, and is
    looked up nowhere.
    """
    if value is None or value.count(_SEPARATOR) != 1:
        return None
    selector, _, validator = value.partition(_SEPARATOR)
    if _decoded_length(selector) != SELECTOR_BYTES or _decoded_length(validator) != VALIDATOR_BYTES:
        return None
    return selector, validator


def keyed_hash(
    secret: str,
    selector: str,
    realm: str,
    user_identifier: str,
    validator: str,
) -> str:
    """Return the keyed hash of ``validator``, bound to the browser, the realm and the user.

    Binding the selector, the realm and the user into the hash keeps a
    validator from proving any other browser, or the same browser for anyone
    else, even were two stored records swapped.
    """
    bound = json.dumps([selector, realm, user_identifier, validator], separators=(",", ":"))
    return hmac.new(secret.encode("utf-8"), bound.encode("utf-8"), hashlib.sha256).hexdigest()


def _encoded(raw: bytes) -> str:
    """Return ``raw`` as unpadded base64url text."""
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _decoded_length(text: str) -> int | None:
    """Return how many bytes the unpadded base64url ``text`` decodes to, or ``None``.

    Text outside the base64url alphabet is refused before it is decoded.
    """
    decoded = decoded_base64url(text)
    if decoded is None:
        return None
    # Only the canonical spelling counts: a value written here reads back as itself.
    return len(decoded) if _encoded(decoded) == text else None
