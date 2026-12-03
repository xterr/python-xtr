"""A message that carries what it needs to translate itself later."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from .translator_interface import TranslatorInterface

__all__ = ["TranslatableInterface"]


@runtime_checkable
class TranslatableInterface(Protocol):
    """A value that becomes text once a translator and a locale are known.

    Code that produces a message often runs before the locale is decided — a flash notice
    stored on one request and shown on the next, a label built where no translator is at
    hand. Such code returns a translatable instead of text, and whoever renders it calls
    :meth:`trans` with the translator and locale of that moment. A translatable handed to a
    translator as a message parameter is translated the same way before being written in.
    """

    def trans(self, translator: TranslatorInterface, locale: str | None = None) -> str:
        """Return this message translated by ``translator``.

        Args:
            translator: The translator to read the text from.
            locale: The locale to translate into, or ``None`` for the translator's current
                one.

        Returns:
            The translated message.
        """
        ...
