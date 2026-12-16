"""A paper size: the width and the height of a page, in one unit."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from .unit import Unit

__all__ = ["PaperSizeInterface"]


@runtime_checkable
class PaperSizeInterface(Protocol):
    """The width and the height of a page, in one unit.

    :class:`~xtr_gotenberg.enumeration.PaperSize` gives the standard sizes Gotenberg knows by
    name; an application lays pages out on any other — a label, a receipt roll — by giving an
    object of its own with these three attributes.
    """

    @property
    def width(self) -> float:
        """The width of the page, portrait, in :attr:`unit`."""
        ...

    @property
    def height(self) -> float:
        """The height of the page, portrait, in :attr:`unit`."""
        ...

    @property
    def unit(self) -> Unit:
        """The unit :attr:`width` and :attr:`height` are in."""
        ...
