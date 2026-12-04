"""The message formatter contract is checkable at runtime by shape alone."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_translation.formatter import MessageFormatterInterface

if TYPE_CHECKING:
    from collections.abc import Mapping


class _Conforming:
    def format(
        self, message: str, locale: str, parameters: Mapping[str, object] | None = None
    ) -> str:
        del locale, parameters
        return message


def test_a_class_with_format_satisfies_the_contract() -> None:
    assert isinstance(_Conforming(), MessageFormatterInterface)


def test_an_object_without_it_does_not() -> None:
    assert not isinstance(object(), MessageFormatterInterface)
