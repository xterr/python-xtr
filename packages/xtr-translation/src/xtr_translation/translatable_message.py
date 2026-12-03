"""A message whose translation waits until a translator and a locale are at hand."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_translation_contracts import TranslatableInterface

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation_contracts import TranslatorInterface

__all__ = ["TranslatableMessage"]


@final
class TranslatableMessage(TranslatableInterface):
    """A message id with its parameters and domain, translated whenever it is rendered.

    Code that builds a message before the locale is known — a notice kept for the next
    request, a label built far from any translator — returns one of these, and the code that
    renders it hands over the translator and locale of that moment. A parameter that is itself
    translatable is translated in the same locale first.

    Example:
        >>> message = TranslatableMessage("Hello %name%", {"%name%": "Ana"})
        >>> message.trans(IdentityTranslator())
        'Hello Ana'
    """

    __slots__ = ("_domain", "_message", "_parameters")

    def __init__(
        self,
        message: str,
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
    ) -> None:
        """Keep ``message`` for later translation.

        Args:
            message: The message, or the id a catalogue stores it under.
            parameters: Values written into the message in place of their names.
            domain: The group of messages to look in, or ``None`` for the default.
        """
        self._message = message
        self._parameters: dict[str, object] = dict(parameters or {})
        self._domain = domain

    @override
    def __str__(self) -> str:
        """Return the message untranslated."""
        return self._message

    def get_message(self) -> str:
        """Return the message, or the id a catalogue stores it under."""
        return self._message

    def get_parameters(self) -> dict[str, object]:
        """Return the values written into the message in place of their names."""
        return dict(self._parameters)

    def get_domain(self) -> str | None:
        """Return the group of messages to look in, or ``None`` for the default."""
        return self._domain

    @override
    def trans(self, translator: TranslatorInterface, locale: str | None = None) -> str:
        parameters = {
            key: value.trans(translator, locale)
            if isinstance(value, TranslatableInterface)
            else value
            for key, value in self._parameters.items()
        }
        return translator.trans(self._message, parameters, self._domain, locale)
