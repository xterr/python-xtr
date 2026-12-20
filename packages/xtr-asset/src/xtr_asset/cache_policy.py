"""How long a browser keeps a file the application hands out."""

from __future__ import annotations

from enum import StrEnum
from typing import Final, assert_never

__all__ = ["CachePolicy"]

_FOR_GOOD: Final = "public, max-age=31536000, immutable"
"""A year, the longest a browser is asked to keep anything, and never asked about again."""


class CachePolicy(StrEnum):
    """How long a browser keeps a delivered file, named as a package configures it.

    - ``IMMUTABLE`` keeps it for good: only a file named after its content —
      one a manifest maps to — may be, since a new build writes a new name.
    - ``VALIDATORS`` keeps it, asking each time whether it changed; the file
      carries its ``ETag`` and ``Last-Modified``, so an unchanged one is
      answered ``304 Not Modified`` without its content.
    - ``NO_CACHE`` keeps it, but asks each time and gets it whole: the file
      carries no ``ETag`` or ``Last-Modified`` to ask with.
    - ``NO_STORE`` never keeps it.
    """

    IMMUTABLE = "immutable"
    VALIDATORS = "validators"
    NO_CACHE = "no_cache"
    NO_STORE = "no_store"

    @property
    def cache_control(self) -> str:
        """Return the ``Cache-Control`` a delivered file carries."""
        match self:
            case CachePolicy.IMMUTABLE:
                return _FOR_GOOD
            case CachePolicy.VALIDATORS | CachePolicy.NO_CACHE:
                return "no-cache"
            case CachePolicy.NO_STORE:
                return "no-store"
            case _:  # pragma: no cover -- exhaustive over the policies
                assert_never(self)

    @property
    def validated(self) -> bool:
        """Tell whether a delivered file carries its ``ETag`` and ``Last-Modified``.

        A browser asks with them whether a file it kept changed; without
        them it can only fetch the whole file again.
        """
        return self in {CachePolicy.IMMUTABLE, CachePolicy.VALIDATORS}
