"""What the push, pull and source-update commands share: the local files, read and narrowed."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from xtr_console import escape

from xtr_translation.exception import InvalidArgumentError
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.message_catalogue_interface import INTL_DOMAIN_SUFFIX
from xtr_translation.provider import FilteringProvider
from xtr_translation.translator_bag import TranslatorBag

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from xtr_console import ConsoleStyle

    from xtr_translation.provider import ProviderInterface, TranslationProviderCollection
    from xtr_translation.reader import TranslationReaderInterface

__all__ = [
    "filter_catalogue",
    "pick_provider",
    "provider_domains",
    "provider_label",
    "read_local_translations",
]


def read_local_translations(
    reader: TranslationReaderInterface,
    locales: Sequence[str],
    domains: Sequence[str],
    translation_paths: Sequence[str],
) -> TranslatorBag:
    """Read the files under ``translation_paths`` into a bag, one catalogue per locale.

    Args:
        reader: What reads the files of a directory into a catalogue.
        locales: The locales to read.
        domains: The domains to keep, each with its ICU messages; empty keeps every domain.
        translation_paths: The directories to read, a later one overriding an earlier one.
    """
    bag = TranslatorBag()
    for locale in locales:
        catalogue = MessageCatalogue(locale)
        for path in translation_paths:
            reader.read(path, catalogue)
        if not domains:
            bag.add_catalogue(catalogue)
        for domain in domains:
            bag.add_catalogue(filter_catalogue(catalogue, domain))
    return bag


def filter_catalogue(catalogue: MessageCatalogue, domain: str) -> MessageCatalogue:
    """Return a catalogue holding only ``domain`` of ``catalogue``, its ICU messages kept apart.

    The resources come along, and the metadata of the domain's messages, so a file written
    from the result keeps what the one read held.
    """
    filtered = MessageCatalogue(catalogue.get_locale())
    intl_domain = domain + INTL_DOMAIN_SUFFIX
    intl_messages = catalogue.all(intl_domain)
    if intl_messages:
        filtered.add(intl_messages, intl_domain)
    messages = {
        key: text for key, text in catalogue.all(domain).items() if key not in intl_messages
    }
    if messages:
        filtered.add(messages, domain)
    for resource in catalogue.get_resources():
        filtered.add_resource(resource)
    # An empty key and domain read every domain's metadata, keyed by domain then by key.
    metadata = cast("Mapping[str, Mapping[str, object]]", catalogue.get_metadata("", ""))
    for bucket in (intl_domain, domain):
        for key, value in metadata.get(bucket, {}).items():
            filtered.set_metadata(key, value, bucket)
    return filtered


def pick_provider(
    provider_collection: TranslationProviderCollection, name: str | None, io: ConsoleStyle
) -> ProviderInterface | None:
    """Return the provider named ``name`` — the only one configured when ``name`` is ``None``.

    Returns:
        The provider, or ``None`` once the refusal, naming the providers configured, is written.
    """
    if name is None:
        names = provider_collection.keys()
        if len(names) != 1:
            io.error(escape(f'Name the provider to use. Available: "{provider_collection}".'))
            return None
        name = names[0]
    try:
        return provider_collection.get(name)
    except InvalidArgumentError as error:
        io.error(escape(str(error)))
        return None


def provider_domains(provider: ProviderInterface) -> list[str]:
    """Return the domains configured for ``provider``; none when it is not narrowed to some."""
    return list(provider.domains) if isinstance(provider, FilteringProvider) else []


def provider_label(provider: ProviderInterface) -> str:
    """Return the service ``provider`` reaches: the scheme its name starts with, or the name."""
    return str(provider).partition("://")[0]
