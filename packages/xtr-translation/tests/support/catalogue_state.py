"""Everything a catalogue holds, as plain values two catalogues can be compared by."""

from __future__ import annotations

from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.message_catalogue_interface import (
    INTL_DOMAIN_SUFFIX,
    MessageCatalogueInterface,
)

__all__ = ["catalogue_state"]


def catalogue_state(catalogue: MessageCatalogueInterface) -> tuple[object, ...]:
    """Return the locale, every non-empty bucket and the metadata ``catalogue`` holds.

    The ICU and plain buckets of a domain are kept apart, so two catalogues holding the same
    message in different buckets compare unequal.
    """
    assert isinstance(catalogue, MessageCatalogue)
    buckets: dict[str, dict[str, str]] = {}
    for domain in catalogue.get_domains():
        icu = catalogue.all(domain + INTL_DOMAIN_SUFFIX)
        plain = {key: value for key, value in catalogue.all(domain).items() if key not in icu}
        if icu:
            buckets[domain + INTL_DOMAIN_SUFFIX] = icu
        if plain:
            buckets[domain] = plain
    return (
        catalogue.get_locale(),
        buckets,
        catalogue.get_metadata("", ""),
        catalogue.get_catalogue_metadata("", ""),
    )
