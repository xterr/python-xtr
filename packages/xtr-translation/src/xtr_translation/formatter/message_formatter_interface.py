"""What turns a message and its parameters into the text a reader sees."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["MessageFormatterInterface"]


@runtime_checkable
class MessageFormatterInterface(Protocol):
    """Formats a message already in the right language.

    Translation picks the text; formatting writes the parameters into it and picks the plural
    form the count asks for. Keeping the two apart lets a catalogue's text be formatted the
    same way whichever catalogue it came from.
    """

    def format(
        self, message: str, locale: str, parameters: Mapping[str, object] | None = None
    ) -> str:
        """Return ``message`` with its parameters written in.

        Args:
            message: The text to format, plural forms and placeholders included.
            locale: The locale whose plural rules choose the form.
            parameters: Values written into the message in place of their names.

        Returns:
            The formatted message.
        """
        ...
