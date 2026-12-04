from __future__ import annotations

from xtr_translation.message_catalogue_interface import (
    INTL_DOMAIN_SUFFIX,
    MessageCatalogueInterface,
)


def test_the_icu_domain_suffix() -> None:
    assert INTL_DOMAIN_SUFFIX == "+intl-icu"


def test_an_object_without_the_catalogue_methods_does_not_satisfy_it() -> None:
    assert not isinstance(object(), MessageCatalogueInterface)
