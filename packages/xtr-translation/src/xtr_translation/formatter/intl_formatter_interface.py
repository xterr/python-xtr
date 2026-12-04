"""What formats ICU message patterns."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["IntlFormatterInterface"]


@runtime_checkable
class IntlFormatterInterface(Protocol):
    """Formats messages written in the ICU MessageFormat syntax.

    The syntax that lets one message carry plural, select and number or date arguments
    (``{count, plural, one {# file} other {# files}}``), with the rules of the locale it is
    formatted for. See https://unicode-org.github.io/icu/userguide/format_parse/messages/.
    """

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
        ...
