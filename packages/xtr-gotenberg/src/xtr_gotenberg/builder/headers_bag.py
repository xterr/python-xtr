"""The headers one request sends."""

from __future__ import annotations

from typing import final

from ._bag import Bag

__all__ = ["HeadersBag"]


@final
class HeadersBag(Bag):
    """The headers of one request that say how Gotenberg handles it, each under its name.

    The name of the file it makes, the trace it logs under, where a webhook delivers: held
    as the builder was given them, and only turned into text when the payload is built.
    """

    __slots__ = ()
