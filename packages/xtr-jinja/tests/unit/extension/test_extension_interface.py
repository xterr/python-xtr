from __future__ import annotations

from xtr_jinja.extension import AbstractExtension, ExtensionInterface


def test_an_abstract_extension_is_an_extension() -> None:
    assert isinstance(AbstractExtension(), ExtensionInterface)


def test_an_object_without_the_getters_is_not_an_extension() -> None:
    class Filters:
        def get_filters(self) -> dict[str, object]:
            return {}

    assert not isinstance(Filters(), ExtensionInterface)
