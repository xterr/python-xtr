"""One entry of an accept header."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final, Self, final, override

from ._header_utils import combine, join_attributes, split_parameters

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["AcceptHeaderItem"]

# The number a quality's text opens with. Only ASCII digits make one, and no word does: a
# sender may write anything after "q=", and "nan" read as a number would sort nowhere. The
# number is then held to the range a quality has, 0 to 1, so "1e999" is no infinity.
_LEADING_NUMBER: Final = re.compile(
    r"[ \t\n\r\v\f]*([+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)"
)


def _quality(text: str) -> float:
    """Return the quality ``text`` gives: the number it opens with, or none at all.

    Text that opens with no number asks for nothing, so it reads as ``0.0`` rather than
    failing the whole header it arrived in.
    """
    number = _LEADING_NUMBER.match(text)

    return min(max(float(number.group(1)), 0.0), 1.0) if number is not None else 0.0


@final
class AcceptHeaderItem:
    """One entry of an accept header: a value, how much it is wanted, and its parameters.

    An item is read in steps — its value, then the parameters written after it, then its
    place in the header — so it is built up through setters rather than all at once. The
    quality is a parameter like the others in the header, but not here: ``q`` is read into
    :meth:`get_quality`, never kept among the attributes, and an item nobody weighed is
    wanted fully, ``1.0``.
    """

    __slots__ = ("_attributes", "_index", "_quality", "_value")

    def __init__(self, value: str, attributes: Mapping[str, str] | None = None) -> None:
        """Build an item from its value and its parameters.

        Args:
            value: The value the item names — a language, a media type, a charset.
            attributes: Its parameters, each name mapped to its value; ``q`` among them sets
                the quality.
        """
        self._value = value
        self._quality = 1.0
        self._index = 0
        self._attributes: dict[str, str] = {}
        for name, attribute in (attributes or {}).items():
            _ = self.set_attribute(name, attribute)

    @classmethod
    def from_string(cls, item_value: str | None) -> Self:
        """Read an item from its text: a value, then parameters separated by semicolons.

        Quotes are taken off wherever they are, so a quoted value may hold the separators
        themselves. Parameter names are read in lower case, and one written without a value
        reads as set, ``"1"``. Text the item cannot be read from is an item of no value
        rather than an error: it arrived from whoever sent the request.

        Args:
            item_value: The text, as one entry of a header writes it; ``None`` reads as
                empty.

        Returns:
            The item.
        """
        parameters = split_parameters(item_value or "")
        if not parameters:
            return cls("")

        # The item's value is the first thing written; an equals sign there adds nothing.
        (value, _), *attributes = parameters

        return cls(value, combine(attributes))

    @override
    def __str__(self) -> str:
        """Return the item written back as header text, its quality only when below full."""
        text = f"{self._value};q={self._quality}" if self._quality < 1 else self._value
        if self._attributes:
            text += f"; {join_attributes(self._attributes)}"

        return text

    def set_value(self, value: str) -> Self:
        """Replace the value the item names.

        Args:
            value: The new value.

        Returns:
            This item.
        """
        self._value = value

        return self

    def get_value(self) -> str:
        """Return the value the item names, as it was written."""
        return self._value

    def set_quality(self, quality: float) -> Self:
        """Set how much the item is wanted.

        Args:
            quality: The weight, ``1.0`` for fully and ``0.0`` for not at all.

        Returns:
            This item.
        """
        self._quality = quality

        return self

    def get_quality(self) -> float:
        """Return how much the item is wanted: ``1.0`` unless a quality was given."""
        return self._quality

    def set_index(self, index: int) -> Self:
        """Set the item's place in the header, which breaks a tie between equal qualities.

        Args:
            index: The place, counted from ``0``.

        Returns:
            This item.
        """
        self._index = index

        return self

    def get_index(self) -> int:
        """Return the item's place in the header, counted from ``0``."""
        return self._index

    def has_attribute(self, name: str) -> bool:
        """Tell whether the item carries the parameter ``name``, as the name is written."""
        return name in self._attributes

    def get_attribute(self, name: str, default: str | None = None) -> str | None:
        """Return the value of the parameter ``name``.

        Args:
            name: The parameter's name, as it is written.
            default: What to return when the item does not carry it.

        Returns:
            The parameter's value, or ``default``.
        """
        return self._attributes.get(name, default)

    def get_attributes(self) -> Mapping[str, str]:
        """Return every parameter the item carries, its quality left out."""
        return dict(self._attributes)

    def set_attribute(self, name: str, value: str) -> Self:
        """Set a parameter of the item; ``q`` sets its quality instead.

        A quality is read from the number its text opens with, and as ``0.0`` from text that
        opens with none.

        Args:
            name: The parameter's name.
            value: Its value.

        Returns:
            This item.
        """
        if name == "q":
            self._quality = _quality(value)
        else:
            self._attributes[name] = value

        return self
