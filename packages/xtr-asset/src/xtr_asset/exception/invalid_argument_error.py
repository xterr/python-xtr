"""A package was given an argument it cannot work with."""

from __future__ import annotations

from .asset_error import AssetError

__all__ = ["InvalidArgumentError"]


class InvalidArgumentError(AssetError, ValueError):
    """A package was given an argument it cannot work with.

    Raised where the argument is given — a base URL naming no host, an empty
    list of them — rather than at the first URL resolved with it, inside a
    template being rendered.

    Also a :class:`ValueError`, so code that already guards its configuration
    with ``except ValueError`` keeps working without learning a new exception.

    Attributes:
        reason: What is wrong with the argument.
    """

    reason: str

    def __init__(self, reason: str) -> None:
        """Record what is wrong with the argument."""
        self.reason = reason
        super().__init__(reason)
