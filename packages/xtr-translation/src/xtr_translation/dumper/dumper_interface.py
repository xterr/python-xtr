"""What writes a catalogue out answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["DumperInterface"]


@runtime_checkable
class DumperInterface(Protocol):
    """Writes the messages of a catalogue somewhere, in one format.

    No option is common to every dumper: each documents those it reads.
    """

    def dump(
        self, messages: MessageCatalogueInterface, options: Mapping[str, object] | None = None
    ) -> None:
        """Write out every domain of ``messages``.

        Raises:
            InvalidArgumentError: If an option the dumper needs is missing or of the wrong type.
        """
        ...
