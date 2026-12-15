"""The error every other error of this package derives from."""

from __future__ import annotations

__all__ = ["JinjaError"]


class JinjaError(Exception):
    """Something templating could not do — catch this to catch them all."""
