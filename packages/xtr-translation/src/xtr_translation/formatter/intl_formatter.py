"""ICU message patterns formatted with the ICU library itself."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Final, final

from icu4py.messageformat import MessageFormat
from xtr_translation_contracts import InvalidArgumentError

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["IntlFormatter"]

_CACHED_PATTERNS: Final = 4096
"""How many parsed patterns are kept before the cache starts over."""

# What ICU takes as an argument value as it is; anything else reaches it as its text.
# ``datetime`` is a ``date``, so it is covered too.
type _IcuValue = int | float | str | Decimal | date


def _icu_value(value: object) -> _IcuValue:
    """``value`` as ICU takes it: unchanged when it can, else as its text."""
    if isinstance(value, int | float | str | Decimal | date):
        return value
    return str(value)


@final
class IntlFormatter:
    """Formats ICU MessageFormat patterns, each one parsed once per locale.

    Parameter names may keep the decoration the plain message syntax uses: ``%name%`` and
    ``{{ name }}`` both fill the ``{name}`` argument, so one set of parameters serves either
    kind of message.
    """

    __slots__ = ("_cache",)

    def __init__(self) -> None:
        """Create a formatter with nothing parsed yet."""
        self._cache: dict[tuple[str, str], MessageFormat] = {}

    def format_intl(
        self, message: str, locale: str, parameters: Mapping[str, object] | None = None
    ) -> str:
        """Return the ICU pattern ``message`` formatted for ``locale``.

        Args:
            message: The ICU MessageFormat pattern; an empty one formats to an empty string.
            locale: The locale whose plural rules and number and date formats apply.
            parameters: The pattern's arguments, by name.

        Returns:
            The formatted message.

        Raises:
            InvalidArgumentError: If the pattern is malformed or an argument cannot be
                formatted the way the pattern asks.
        """
        if message == "":
            return ""

        formatter = self._cache.get((locale, message))
        if formatter is None:
            try:
                formatter = MessageFormat(message, locale)
            except ValueError as error:
                raise InvalidArgumentError(f"Invalid message format: {error}") from error
            if len(self._cache) >= _CACHED_PATTERNS:
                # A locale may come from a request: a bound keeps a client naming locale after
                # locale from growing the cache, at the cost of parsing again after a reset.
                self._cache.clear()
            self._cache[locale, message] = formatter

        arguments: dict[str, _IcuValue] = {}
        for name, value in (parameters or {}).items():
            key = name.strip("%{ }") if name[:1] in {"%", "{"} else name
            arguments[key] = _icu_value(value)

        try:
            return formatter.format(arguments)
        except RuntimeError as error:
            # ICU parsed the pattern but could not apply it to these values, such as text
            # given to a number argument.
            raise InvalidArgumentError(f"Unable to format message: {error}") from error
