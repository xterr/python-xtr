"""Telling a URL that already says where it points from a path a package resolves."""

from __future__ import annotations

import re
from typing import Final

__all__ = ["is_absolute_url"]

_ABSOLUTE_URL: Final = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//)", re.IGNORECASE)
"""A scheme — ``https:``, ``data:``, ``mailto:`` — or a protocol-relative ``//``."""


def is_absolute_url(path: str) -> bool:
    """Return whether ``path`` is a URL of its own, to be handed back untouched.

    Any scheme counts, not only those of a web address: an inline ``data:``
    image or a ``mailto:`` link is just as complete, and prefixing one would
    break it.
    """
    return _ABSOLUTE_URL.match(path) is not None
