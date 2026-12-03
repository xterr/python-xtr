"""What finds the messages an application's code uses answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Iterable
    from os import PathLike

    from xtr_translation.message_catalogue import MessageCatalogue

__all__ = ["ExtractorInterface"]


@runtime_checkable
class ExtractorInterface(Protocol):
    """Finds the messages written in source files and adds them to a catalogue.

    The commands comparing the messages an application uses with those it translates learn the
    first through one. Each message found is added with its id, behind the prefix set, as its
    translation, so a missing translation stands out once dumped.
    """

    def extract(
        self,
        resource: str | PathLike[str] | Iterable[str | PathLike[str]],
        catalogue: MessageCatalogue,
    ) -> None:
        """Add to ``catalogue`` the messages used in ``resource``.

        Args:
            resource: A file, a directory searched through, or several files.
            catalogue: The catalogue the messages go into.
        """
        ...

    def set_prefix(self, prefix: str) -> None:
        """Write ``prefix`` before the id of each message found, as its translation.

        Args:
            prefix: The text put before the id; empty by default.
        """
        ...
