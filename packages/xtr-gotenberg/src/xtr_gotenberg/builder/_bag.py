"""What the two bags of a builder have in common: named values, kept in order."""

from __future__ import annotations

__all__ = ["Bag"]


class Bag:
    """Named values, in the order their names were first set.

    A builder's setters write here and nothing is sent: the request is put together from
    what the bag holds only when a document is asked for. Setting a name again replaces its
    value and keeps its place, so the order a request is written in does not depend on how
    often an option was changed.
    """

    __slots__: tuple[str, ...] = ("_values",)

    def __init__(self) -> None:
        """Start with nothing."""
        self._values: dict[str, object] = {}

    def get(self, name: str, default: object = None) -> object:
        """Return the value held under ``name``, or ``default`` when there is none."""
        return self._values.get(name, default)

    def set(self, name: str, value: object) -> None:
        """Hold ``value`` under ``name``, in place of what was there."""
        self._values[name] = value

    def unset(self, name: str) -> None:
        """Forget ``name``; one that was never set is left alone."""
        _ = self._values.pop(name, None)

    def all(self) -> dict[str, object]:
        """Return a copy of everything held, in order."""
        return dict(self._values)
