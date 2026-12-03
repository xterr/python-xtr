from __future__ import annotations

from xtr_translation.exception import ProviderError, ProviderErrorInterface, TranslationError


def test_it_is_a_translation_error() -> None:
    assert issubclass(ProviderError, TranslationError)


def test_it_carries_the_debug_output_of_the_exchange() -> None:
    error = ProviderError("Unable to push.", debug="> PUT /translations\n< 500")

    assert str(error) == "Unable to push."
    assert error.debug == "> PUT /translations\n< 500"


def test_its_debug_output_is_empty_when_none_was_recorded() -> None:
    assert not ProviderError("Unable to pull.").debug


def test_it_satisfies_its_interface() -> None:
    assert isinstance(ProviderError("x"), ProviderErrorInterface)
