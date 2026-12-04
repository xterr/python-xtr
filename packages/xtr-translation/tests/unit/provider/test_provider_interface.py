from __future__ import annotations

from xtr_translation.provider import ProviderInterface


class NotAProvider:
    """Has a name, but none of the operations."""


def test_an_object_without_the_operations_is_not_a_provider() -> None:
    assert not isinstance(NotAProvider(), ProviderInterface)
