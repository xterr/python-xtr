"""Reading a header into its items and their parameters, and writing parameters back.

A header of this shape lists items separated by commas, each one a value followed by
parameters separated by semicolons, each parameter a name, an equals sign and a value. Any of
them may be quoted, so a separator inside quotes belongs to the text around it, and a quote
left open runs to the end. Text that strays from that shape is still read as far as it goes,
never refused: the header comes from whoever sent the request.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

__all__ = [
    "Parameter",
    "combine",
    "join_attributes",
    "quote",
    "split_items",
    "split_parameters",
    "unquote",
    "wrap_in_quotes",
]

# A parameter's name, and its value: ``None`` when it was written without one.
type Parameter = tuple[str, str | None]

# One piece of a header as read: its text, and the separator it is when it is one.
type _Token = tuple[str, str | None]

# What a header may be padded with, none of it part of a value. Every character the
# expressions below read as whitespace is here, so a run of it at either end is dropped
# before reading rather than tried, and given up on, from each of its positions in turn.
_PADDING: Final = " \t\n\r\x00\x0b\x0c"

# A value made of these characters alone needs no quotes.
_UNQUOTED: Final = re.compile(r"[A-Za-z0-9!#$%&'*.^_`|~-]+")

_ESCAPE_OR_QUOTE: Final = re.compile(r'\\(.)|"')

# A flag — a parameter written without a value — reads as set.
_FLAG: Final = "1"


def _token_pattern(separators: str) -> re.Pattern[str]:
    """Return the expression that reads a header separated by ``separators`` into tokens.

    A token is either a run of a value — plain text, quoted strings and the whitespace
    between them — or one separator with the whitespace around it. The runs are possessive,
    and whitespace joins a value only when more of the value follows it, so a value is never
    given back once read: a run of whitespace before a separator costs no more than its
    length.
    """
    escaped = re.escape(separators)
    return re.compile(
        rf"""
        (?!\s)
        (?:
            "(?:[^"\\]|\\.)*(?:"|\\|$)          # a quoted string, closed or left open
        |
            [^"\s{escaped}]++                   # plain text
        |
            [^\S{escaped}]++(?![{escaped}]|$)   # whitespace with more of the value after it
        )++
        |
        \s*(?P<separator>[{escaped}])\s*
        """,
        re.VERBOSE | re.ASCII,
    )


_ITEM_TOKENS: Final = _token_pattern(",;=")
_PARAMETER_TOKENS: Final = _token_pattern(";=")


def _tokens(pattern: re.Pattern[str], header: str) -> list[_Token]:
    """Return the tokens ``header`` is written in, in order."""
    return [
        (found.group(), found.group("separator"))
        for found in pattern.finditer(header.strip(_PADDING))
    ]


def _between(tokens: Sequence[_Token], separator: str) -> list[list[_Token]]:
    """Return the runs of ``tokens`` that ``separator`` divides, the empty ones left out."""
    runs: list[list[_Token]] = [[]]
    for token in tokens:
        if token[1] == separator:
            runs.append([])
        else:
            runs[-1].append(token)

    return [run for run in runs if run]


def _parameter(tokens: Sequence[_Token]) -> Parameter:
    """Return the parameter ``tokens`` write: a name, and the value after its first equals sign.

    Only the first equals sign separates; any after it belong to the value as written.
    """
    name = ""
    value: str | None = None
    for text, separator in tokens:
        if value is None and separator is not None:
            value = ""
        elif value is None:
            name += unquote(text)
        else:
            value += unquote(text)

    return name, value


def split_items(header: str) -> list[list[Parameter]]:
    """Return the items a comma-separated header lists, each one as the parameters it is written as.

    Args:
        header: The header value, as it arrived.

    Returns:
        One list per item, in the order the header lists them; an item's first parameter
        names its value. Commas with nothing between them list no item.
    """
    items: list[list[Parameter]] = []
    for item in _between(_tokens(_ITEM_TOKENS, header), ","):
        parameters = [_parameter(run) for run in _between(item, ";")]
        if parameters:
            items.append(parameters)

    return items


def split_parameters(text: str) -> list[Parameter]:
    """Return the parameters one item is written as, commas being part of them.

    Args:
        text: One item of a header, as it arrived.

    Returns:
        Its parameters, in order; the first names the item's value.
    """
    return [_parameter(run) for run in _between(_tokens(_PARAMETER_TOKENS, text), ";")]


def combine(parameters: Iterable[Parameter]) -> Mapping[str, str]:
    """Return ``parameters`` as attributes, each named in lower case.

    Parameter names are matched without regard to case, so they are kept in one. A flag —
    a parameter written without a value — reads as set, ``"1"``, and a name written twice
    keeps the last of its values.

    Args:
        parameters: The parameters, as :func:`split_parameters` reads them.

    Returns:
        Each name mapped to its value.
    """
    return {name.lower(): _FLAG if value is None else value for name, value in parameters}


def join_attributes(attributes: Mapping[str, str]) -> str:
    """Return ``attributes`` written back as parameters, separated by semicolons.

    Args:
        attributes: Each name mapped to its value.

    Returns:
        The parameters, each value quoted where it has to be.
    """
    return "; ".join(f"{name}={quote(value)}" for name, value in attributes.items())


def quote(value: str) -> str:
    """Return ``value`` as a header writes it: bare when it can be, quoted otherwise.

    Args:
        value: The value to write.

    Returns:
        The value itself when it is made only of the characters a bare value may carry, and
        quoted, with its quotes and backslashes escaped, when it is not.
    """
    if _UNQUOTED.fullmatch(value):
        return value

    return wrap_in_quotes(value)


def wrap_in_quotes(value: str) -> str:
    """Return ``value`` between quotes, its quotes and backslashes escaped.

    Args:
        value: The value to quote.

    Returns:
        The quoted value.
    """
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')

    return f'"{escaped}"'


def unquote(value: str) -> str:
    """Return ``value`` with its quotes taken off and its escapes undone.

    Args:
        value: The text as a header wrote it.

    Returns:
        The text it stands for: every quote dropped, and every character a backslash
        escapes kept without the backslash.
    """
    return _ESCAPE_OR_QUOTE.sub(r"\1", value)
