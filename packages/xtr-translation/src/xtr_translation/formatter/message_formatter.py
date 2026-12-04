"""The formatter a translator writes its messages through."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_translation.formatter.intl_formatter import IntlFormatter
from xtr_translation.identity_translator import IdentityTranslator

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation_contracts import TranslatorInterface

    from xtr_translation.formatter.intl_formatter_interface import IntlFormatterInterface

__all__ = ["MessageFormatter"]


@final
class MessageFormatter:
    """Formats both kinds of message: the plain pipe-and-placeholder ones and ICU patterns.

    Plain messages go through a translator that translates nothing — it only picks the plural
    form and writes the parameters in, which is all formatting needs of it. ICU patterns go to
    an ICU formatter.
    """

    __slots__ = ("_intl_formatter", "_translator")

    def __init__(
        self,
        translator: TranslatorInterface | None = None,
        intl_formatter: IntlFormatterInterface | None = None,
    ) -> None:
        """Create a formatter.

        Args:
            translator: Chooses plural forms and writes parameters into plain messages; it is
                handed text that is already translated, so it must not translate it again.
                Defaults to an :class:`~xtr_translation.identity_translator.IdentityTranslator`.
            intl_formatter: Formats ICU patterns. Defaults to an
                :class:`~xtr_translation.formatter.intl_formatter.IntlFormatter`.
        """
        self._translator: TranslatorInterface = (
            IdentityTranslator() if translator is None else translator
        )
        self._intl_formatter: IntlFormatterInterface = (
            IntlFormatter() if intl_formatter is None else intl_formatter
        )

    def format(
        self, message: str, locale: str, parameters: Mapping[str, object] | None = None
    ) -> str:
        """Return the plain ``message`` with its plural form chosen and parameters written in.

        Args:
            message: The text to format, plural forms and placeholders included.
            locale: The locale whose plural rules choose the form.
            parameters: Values written into the message in place of their names.

        Returns:
            The formatted message.

        Raises:
            InvalidArgumentError: If no plural form covers the count.
        """
        return self._translator.trans(message, parameters, None, locale)

    def format_intl(
        self, message: str, locale: str, parameters: Mapping[str, object] | None = None
    ) -> str:
        """Return the ICU pattern ``message`` formatted for ``locale``.

        Args:
            message: The ICU MessageFormat pattern.
            locale: The locale whose plural rules and number and date formats apply.
            parameters: The pattern's arguments, by name.

        Returns:
            The formatted message.

        Raises:
            InvalidArgumentError: If the pattern is malformed or an argument cannot be
                formatted the way the pattern asks.
        """
        return self._intl_formatter.format_intl(message, locale, parameters)
