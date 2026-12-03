from __future__ import annotations

from xtr_translation.catalogue_metadata_aware_interface import CatalogueMetadataAwareInterface


class _Conforming:
    def __init__(self) -> None:
        self.store: dict[tuple[str, str], object] = {}

    def get_catalogue_metadata(self, key: str = "", domain: str = "messages") -> object:
        return self.store.get((domain, key))

    def set_catalogue_metadata(self, key: str, value: object, domain: str = "messages") -> None:
        self.store[domain, key] = value

    def delete_catalogue_metadata(self, key: str = "", domain: str = "messages") -> None:
        _ = self.store.pop((domain, key), None)


def test_a_class_with_the_three_catalogue_metadata_methods_satisfies_it() -> None:
    assert isinstance(_Conforming(), CatalogueMetadataAwareInterface)


def test_an_object_without_them_does_not() -> None:
    assert not isinstance(object(), CatalogueMetadataAwareInterface)
