"""Declaring the method of a builder that writes a request header."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._marker import HEADER_NAMES_ATTRIBUTE, attach_names

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

__all__ = ["normalize_headers"]


def normalize_headers[**P](
    header: str, *headers: str
) -> Callable[
    [Callable[P, Iterable[tuple[str, object]]]], Callable[P, Iterable[tuple[str, object]]]
]:
    """Declare a method the normalizer of request headers: what turns their value into text.

    A value a builder holds for a header goes out as it is when it is text, a number, a
    boolean, an enumeration member, or a JSON array or object. Anything else is written by a
    normalizer. It is called with the header's name and the value the builder holds for it,
    and produces the headers to send, each a name and its value::

        class WebhookBehavior(BuilderInterface, ABC):
            @normalize_headers("Gotenberg-Webhook-Extra-Http-Headers")
            def _normalize_extra_headers(
                self, name: str, headers: Mapping[str, str]
            ) -> Iterator[tuple[str, object]]:
                yield name, dict(headers)

    A subclass declaring a normalizer for the same header replaces this one.

    Args:
        header: The header the method normalizes.
        *headers: More headers the same method normalizes.

    Returns:
        A decorator handing the method back as it is, its signature unchanged.

    Raises:
        InvalidNormalizerError: When what is decorated cannot be called.
    """
    names = (header, *headers)

    def mark(
        normalizer: Callable[P, Iterable[tuple[str, object]]],
    ) -> Callable[P, Iterable[tuple[str, object]]]:
        attach_names(normalizer, HEADER_NAMES_ATTRIBUTE, names)
        return normalizer

    return mark
