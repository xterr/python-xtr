"""What every builder is, whichever route it sends to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from .body_bag import BodyBag
    from .headers_bag import HeadersBag

__all__ = ["BuilderInterface"]


@runtime_checkable
class BuilderInterface(Protocol):
    """Collects what one request to Gotenberg sends: its form fields and its headers.

    This is all a behaviour shared by several builders needs to know of the builder it is
    mixed into, so such a mixin derives from this interface, and from ``ABC`` since it leaves
    the bags to the builder::

        class PageBehavior(BuilderInterface, ABC):
            def landscape(self, landscape: bool = True) -> Self:
                self.get_body_bag().set("landscape", landscape)
                return self
    """

    def get_body_bag(self) -> BodyBag:
        """Return the form fields and files collected so far, to read or to add to.

        Returns:
            The bag itself, not a copy.
        """
        ...

    def get_headers_bag(self) -> HeadersBag:
        """Return the headers collected so far, to read or to add to.

        Returns:
            The bag itself, not a copy.
        """
        ...
