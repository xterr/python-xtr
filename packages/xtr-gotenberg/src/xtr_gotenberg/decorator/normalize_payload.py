"""Declaring the method of a builder that writes a form field."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._marker import PAYLOAD_FIELDS_ATTRIBUTE, attach_names

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

__all__ = ["normalize_payload"]


def normalize_payload[**P](
    field: str, *fields: str
) -> Callable[
    [Callable[P, Iterable[tuple[str, object]]]], Callable[P, Iterable[tuple[str, object]]]
]:
    """Declare a method the normalizer of form fields: what turns their value into parts.

    A value a builder holds goes out as it is when Gotenberg reads it that way: text, a
    number, a boolean, an enumeration member, a JSON array or object, a file. Anything else —
    a list of value objects, files to spread over several parts — is written by a normalizer.
    It is called with the field's name and the value the builder holds for it, and produces
    the parts to send, each a field name and its value::

        class CookieBehavior(BuilderInterface, ABC):
            @normalize_payload("cookies")
            def _normalize_cookies(
                self, field: str, cookies: Sequence[Cookie]
            ) -> Iterator[tuple[str, object]]:
                yield field, [cookie.to_json() for cookie in cookies]

    A normalizer may write several parts, under other names than the field's, and none at
    all. A subclass declaring a normalizer for the same field replaces this one.

    Args:
        field: The form field the method normalizes.
        *fields: More fields the same method normalizes.

    Returns:
        A decorator handing the method back as it is, its signature unchanged.

    Raises:
        InvalidNormalizerError: When what is decorated cannot be called.
    """
    names = (field, *fields)

    def mark(
        normalizer: Callable[P, Iterable[tuple[str, object]]],
    ) -> Callable[P, Iterable[tuple[str, object]]]:
        attach_names(normalizer, PAYLOAD_FIELDS_ATTRIBUTE, names)
        return normalizer

    return mark
