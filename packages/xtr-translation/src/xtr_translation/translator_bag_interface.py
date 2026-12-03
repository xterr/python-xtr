"""What hands out message catalogues by locale."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from .message_catalogue_interface import MessageCatalogueInterface

__all__ = ["TranslatorBagInterface"]


@runtime_checkable
class TranslatorBagInterface(Protocol):
    """Holds a catalogue per locale: a translator, or a bag of catalogues read from elsewhere."""

    def get_catalogue(self, locale: str | None = None) -> MessageCatalogueInterface:
        """Return the catalogue of ``locale``.

        Args:
            locale: The locale, or ``None`` for the one in use, where there is such a locale.

        Raises:
            InvalidArgumentError: If the locale is invalid, or ``None`` where there is no locale
                in use.
        """
        ...

    def get_catalogues(self) -> list[MessageCatalogueInterface]:
        """Return every catalogue held, one per locale."""
        ...
