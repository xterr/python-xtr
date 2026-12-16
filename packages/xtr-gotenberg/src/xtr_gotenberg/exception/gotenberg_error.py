"""The error every other error of this package derives from."""

from __future__ import annotations

__all__ = ["GotenbergError"]


class GotenbergError(Exception):
    """Something making a document through Gotenberg failed — catch this to catch them all."""
