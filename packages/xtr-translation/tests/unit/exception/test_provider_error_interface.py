from __future__ import annotations

from xtr_translation.exception import ProviderErrorInterface


class _Conforming:
    @property
    def debug(self) -> str:
        return ""


def test_an_object_carrying_debug_output_satisfies_the_contract() -> None:
    assert isinstance(_Conforming(), ProviderErrorInterface)


def test_an_object_without_it_does_not() -> None:
    assert not isinstance(object(), ProviderErrorInterface)
