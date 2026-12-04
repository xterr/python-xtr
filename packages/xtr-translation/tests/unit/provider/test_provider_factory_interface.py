from __future__ import annotations

from xtr_translation.provider import NullProviderFactory, ProviderFactoryInterface


class NotAFactory:
    """Has none of the operations."""


def test_a_factory_answers_create_and_supports() -> None:
    assert isinstance(NullProviderFactory(), ProviderFactoryInterface)
    assert not isinstance(NotAFactory(), ProviderFactoryInterface)
