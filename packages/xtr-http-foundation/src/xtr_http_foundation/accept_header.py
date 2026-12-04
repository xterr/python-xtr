"""An accept header, read into the items it lists."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final, Self, final, override

from ._header_utils import combine, split_items, wrap_in_quotes
from .accept_header_item import AcceptHeaderItem

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

__all__ = ["AcceptHeader"]

# How much of a value a range names. A parameter the range carries only breaks a tie between
# two of the same rank, so each rank is wider than any count of parameters.
_WHOLE_MEDIA_TYPE: Final = 3000  # text/plain
_ONE_TYPE: Final = 2000  # text/*, or a value that is no media type, named whole
_ANYTHING: Final = 1000  # * or */*

_ANY_VALUE: Final = frozenset({"*", "*/*"})

# A parameter value holding one of these is quoted in an item's key, so the key cannot be
# read two ways.
_SEPARATOR_OR_SPACE: Final = re.compile(r"[\s;,=]", re.ASCII)


@final
class AcceptHeader:
    """An accept header: the items it lists, sorted by how much each one is wanted.

    Items are kept under their value and their parameters, so an item listed twice keeps the
    last of its two entries. Sorting by quality keeps the order the header lists them in
    among items wanted equally, and happens when the items are read rather than as each one
    is added.
    """

    __slots__ = ("_items", "_sorted")

    def __init__(self, items: Iterable[AcceptHeaderItem]) -> None:
        """Build a header listing ``items``.

        Args:
            items: The items, in the order the header lists them.
        """
        self._items: dict[str, AcceptHeaderItem] = {}
        self._sorted = True
        for item in items:
            _ = self.add(item)

    @classmethod
    def from_string(cls, header_value: str | None) -> Self:
        """Read a header from its text: items separated by commas.

        Each item is a value followed by its parameters, separated by semicolons, as
        :meth:`AcceptHeaderItem.from_string` reads one; its place in the header is recorded
        to break ties between equal qualities. Text that strays from that shape is read as far
        as it goes rather than refused: it arrived from whoever sent the request.

        Args:
            header_value: The header's value; ``None`` reads as empty.

        Returns:
            The header.
        """
        items: list[AcceptHeaderItem] = []
        for index, ((value, _), *attributes) in enumerate(split_items(header_value or "")):
            items.append(AcceptHeaderItem(value, combine(attributes)).set_index(index))

        return cls(items)

    @override
    def __str__(self) -> str:
        """Return the header written back as text, its items in the order they are held."""
        return ",".join(str(item) for item in self._items.values())

    def has(self, value: str) -> bool:
        """Tell whether the header lists ``value`` itself, with the same parameters.

        A range covering it — ``*`` for any language, ``text/*`` for any text — is not the
        value; :meth:`get` finds the range that answers for one.

        Args:
            value: An item's text, as a header writes one.

        Returns:
            Whether an item says exactly that.
        """
        return _key(AcceptHeaderItem.from_string(value)) in self._items

    def get(self, value: str) -> AcceptHeaderItem | None:
        """Return the item that answers for ``value``: itself, or the range that covers it best.

        A range covers a value when it names it, names its type with any subtype
        (``text/*``), or names anything (``*`` or ``*/*``) — and carries no parameter the
        value lacks or gives otherwise; names and values of parameters are compared without
        regard to case. Of the ranges covering it, the one naming most of it wins, then the
        one carrying more parameters, then the one wanted most, then the one listed first.

        Args:
            value: An item's text, as a header writes one: a value, optionally with
                parameters.

        Returns:
            The item, or ``None`` when nothing in the header covers ``value``.
        """
        asked = AcceptHeaderItem.from_string(value)
        listed = self._items.get(_key(asked))
        if listed is not None:
            return listed

        covering = [item for item in self._items.values() if _covers(item, asked)]
        if not covering:
            return None

        return min(
            covering,
            key=lambda item: (-_rank(item, asked), -item.get_quality(), item.get_index()),
        )

    def add(self, item: AcceptHeaderItem) -> Self:
        """List ``item``, in place of any item saying the same.

        Args:
            item: The item to list.

        Returns:
            This header.
        """
        self._items[_key(item)] = item
        self._sorted = False

        return self

    def all(self) -> Mapping[str, AcceptHeaderItem]:
        """Return every item, the most wanted first, each under its value and parameters.

        Returns:
            Each item, keyed by its value followed by its parameters in the order of their
            names.
        """
        self._sort()

        return dict(self._items)

    def filter(self, pattern: str | re.Pattern[str]) -> Self:
        """Return a header listing only the items whose value ``pattern`` is found in.

        Args:
            pattern: A regular expression, searched for in each value rather than matched
                against all of it.

        Returns:
            A new header; this one is left as it was.
        """
        return type(self)(
            item for item in self._items.values() if re.search(pattern, item.get_value())
        )

    def first(self) -> AcceptHeaderItem | None:
        """Return the item wanted most, or ``None`` when the header lists none."""
        self._sort()

        return next(iter(self._items.values()), None)

    def _sort(self) -> None:
        """Order the items by quality, the order they are listed in breaking a tie."""
        if self._sorted:
            return

        self._items = dict(
            sorted(
                self._items.items(),
                key=lambda entry: (-entry[1].get_quality(), entry[1].get_index()),
            )
        )
        self._sorted = True


def _key(item: AcceptHeaderItem) -> str:
    """Return the key ``item`` is kept under: its value, then its parameters sorted by name."""
    parameters = "".join(
        f";{name}={wrap_in_quotes(value) if _SEPARATOR_OR_SPACE.search(value) else value}"
        for name, value in sorted(_parameters(item).items())
    )

    return item.get_value() + parameters


def _parameters(item: AcceptHeaderItem) -> Mapping[str, str]:
    """Return the parameters of ``item`` named in lower case, any quality left out."""
    return {
        name.lower(): value for name, value in item.get_attributes().items() if name.lower() != "q"
    }


def _covers(listed: AcceptHeaderItem, asked: AcceptHeaderItem) -> bool:
    """Tell whether the item ``listed`` in a header covers the value ``asked`` about."""
    listed_value = listed.get_value().lower()
    asked_value = asked.get_value().lower()

    if listed_value in _ANY_VALUE:
        return _carries_parameters_of(asked, listed)

    # Only a range naming anything covers a question about anything.
    if asked_value == "*":
        return False

    asked_is_media_type = "/" in asked_value
    if asked_is_media_type != ("/" in listed_value):
        return False

    if not asked_is_media_type:
        return listed_value == asked_value and _carries_parameters_of(asked, listed)

    asked_type, _, asked_subtype = asked_value.partition("/")
    listed_type, _, listed_subtype = listed_value.partition("/")
    if listed_type not in {"*", asked_type} or listed_subtype not in {"*", asked_subtype}:
        return False

    return _carries_parameters_of(asked, listed)


def _carries_parameters_of(asked: AcceptHeaderItem, listed: AcceptHeaderItem) -> bool:
    """Tell whether ``asked`` carries every parameter ``listed`` does, with the same value."""
    carried = _parameters(asked)

    return all(
        name in carried and carried[name].lower() == value.lower()
        for name, value in _parameters(listed).items()
    )


def _rank(listed: AcceptHeaderItem, asked: AcceptHeaderItem) -> int:
    """Return how much of the value ``asked`` about the item ``listed`` names."""
    listed_value = listed.get_value().lower()
    parameter_count = len(_parameters(listed))

    if "/" not in asked.get_value() and "/" not in listed_value:
        rank = _ONE_TYPE if listed_value != "*" else _ANYTHING
        return rank + parameter_count

    listed_type, slash, listed_subtype = listed_value.partition("/")
    if not slash:
        listed_subtype = "*"

    if listed_subtype != "*":
        rank = _WHOLE_MEDIA_TYPE
    elif listed_type != "*":
        rank = _ONE_TYPE
    else:
        rank = _ANYTHING

    return rank + parameter_count
