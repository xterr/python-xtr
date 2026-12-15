"""What the builder decorators record on the method they mark, and how it is read back.

A decorator only writes an attribute on the function it is given: nothing is registered
anywhere, so declaring a builder class costs nothing until one of its builders is used.
:mod:`xtr_gotenberg.builder._registry` reads the attributes back, once per class.
"""

from __future__ import annotations

from typing import Final, cast

from xtr_gotenberg.exception import InvalidNormalizerError

__all__ = [
    "CONFIGURATION_NODE_ATTRIBUTE",
    "HEADER_NAMES_ATTRIBUTE",
    "PAYLOAD_FIELDS_ATTRIBUTE",
    "attach_names",
    "is_configuration_node",
    "names_on",
]

CONFIGURATION_NODE_ATTRIBUTE: Final = "__xtr_gotenberg_configuration_node__"
"""Set to ``True`` on a setter an application's configuration may call."""

PAYLOAD_FIELDS_ATTRIBUTE: Final = "__xtr_gotenberg_payload_fields__"
"""Holds, on a normalizer, the form fields it writes."""

HEADER_NAMES_ATTRIBUTE: Final = "__xtr_gotenberg_header_names__"
"""Holds, on a normalizer, the headers it writes."""


def attach_names(normalizer: object, attribute: str, names: tuple[str, ...]) -> None:
    """Record ``names`` on ``normalizer``, after those it already carries under ``attribute``.

    Raises:
        InvalidNormalizerError: When ``normalizer`` cannot be called — what a decorator
            written above ``@classmethod`` or ``@property`` is handed.
    """
    if not callable(normalizer):
        raise InvalidNormalizerError(
            f"The normalizer of {', '.join(names)} cannot be called: {normalizer!r}. Declare "
            "it on a method, with this decorator closest to it."
        )
    setattr(normalizer, attribute, (*names_on(normalizer, attribute), *names))


def names_on(candidate: object, attribute: str) -> tuple[str, ...]:
    """Return the names recorded on ``candidate`` under ``attribute``, in order."""
    found: object = getattr(candidate, attribute, ())
    if not isinstance(found, tuple):
        return ()
    return tuple(name for name in cast("tuple[object, ...]", found) if isinstance(name, str))


def is_configuration_node(candidate: object) -> bool:
    """Tell whether ``candidate`` is a setter an application's configuration may call."""
    return getattr(candidate, CONFIGURATION_NODE_ATTRIBUTE, False) is True
