"""What code with messages to translate depends on."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["TranslatorInterface"]


@runtime_checkable
class TranslatorInterface(Protocol):
    """Translates messages into the current or a given locale.

    The type a library hands its messages to. Where the translations come from — catalogues,
    file formats, fallback locales — belongs to the implementation the application wires, so
    code that depends on this learns none of it.
    """

    def trans(
        self,
        id: str,  # noqa: A002 — the name every translator call uses.
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        """Return the message translated, its parameters written in.

        When ``parameters`` carries a number under ``%count%``, the message is read as plural
        forms separated by a pipe (``|``), and the form matching that number is the one
        returned. A form may name the counts it covers itself, or leave the choice to the
        locale's plural rules:

        - interval: ``{0} There are no apples|{1} There is one apple|]1,Inf] There are
          %count% apples``
        - indexed: ``There is one apple|There are %count% apples``

        An indexed form may carry a label for the reader's sake (``one: There is one apple``);
        the label changes nothing. The two styles mix: ``{0} There are no apples|one: There is
        one apple|more: There are %count% apples``.

        An interval is a finite set of counts (``{1,2,3,4}``) or a range between two bounds
        (``[1, +Inf]``, ``]-1,2[``). A square bracket includes its bound on the left and a
        reversed one excludes it, and the other way round on the right; ``-Inf`` and ``+Inf``
        stand for the unbounded sides.

        Args:
            id: The message, or the identifier a catalogue stores it under.
            parameters: Values written into the message in place of their names.
            domain: The group of messages to look in, or ``None`` for the default.
            locale: The locale to translate into, or ``None`` for the current one.

        Returns:
            The translated message, parameters written in.

        Raises:
            InvalidArgumentError: If the locale is malformed, or no plural form covers the
                count.
        """
        ...

    def get_locale(self) -> str:
        """Return the locale translations fall to when a call names none."""
        ...
