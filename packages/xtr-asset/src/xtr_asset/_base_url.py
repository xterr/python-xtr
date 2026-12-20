"""Telling a base URL that names the host assets are served from."""

from __future__ import annotations

import re
from typing import Final

__all__ = ["names_a_host"]

_BASE_URL: Final = re.compile(r"^(?:[a-z][a-z0-9+.-]*:)?//[^/]", re.IGNORECASE)
"""A scheme followed by a host — ``https://cdn.example.com`` — or a host behind ``//``."""


def names_a_host(base_url: str) -> bool:
    """Return whether ``base_url`` names the host it points at.

    A scheme must be followed by ``//`` and a host, so ``localhost:8080`` — a
    "scheme" of ``localhost`` — is refused, as is a bare ``cdn.example.com``,
    which a browser would read as a path of the page's own host.
    """
    return _BASE_URL.match(base_url) is not None
