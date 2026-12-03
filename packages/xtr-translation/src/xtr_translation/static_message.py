"""A message that reads the same whatever the locale."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_translation_contracts import TranslatableInterface

if TYPE_CHECKING:
    from xtr_translation_contracts import TranslatorInterface

__all__ = ["StaticMessage"]


@final
class StaticMessage(TranslatableInterface):
    """Text passed where a translatable is expected, left exactly as written.

    For a value that must never be looked up — a name, an order number, text already
    translated — where the receiving code accepts only translatables.

    Example:
        >>> StaticMessage("Order #42").trans(IdentityTranslator(), "fr")
        'Order #42'
    """

    __slots__ = ("_message",)

    def __init__(self, message: str) -> None:
        """Keep ``message`` as the text every translation returns."""
        self._message = message

    def get_message(self) -> str:
        """Return the text, as written."""
        return self._message

    @override
    def trans(self, translator: TranslatorInterface, locale: str | None = None) -> str:
        return self._message
