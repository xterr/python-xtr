"""What reads the translation files kept under a directory answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from os import PathLike

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["TranslationReaderInterface"]


@runtime_checkable
class TranslationReaderInterface(Protocol):
    """Reads the translation files kept under a directory into a catalogue.

    The commands comparing the messages an application uses with those it translates read its
    translation files through one.
    """

    def read(self, directory: str | PathLike[str], catalogue: MessageCatalogueInterface) -> None:
        """Add to ``catalogue`` the messages of the files under ``directory`` in its locale.

        Args:
            directory: Where to look; a directory that does not exist holds no messages.
            catalogue: The catalogue the messages go into; its locale picks the files read.

        Raises:
            NotFoundResourceError: If a file found cannot be opened.
            InvalidResourceError: If a file found holds nothing its format can read.
        """
        ...
