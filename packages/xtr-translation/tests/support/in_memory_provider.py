"""A translation service kept in memory, for the commands that pull from and push to one."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.message_catalogue_interface import INTL_DOMAIN_SUFFIX
from xtr_translation.provider import ProviderInterface
from xtr_translation.translator_bag import TranslatorBag

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface
    from xtr_translation.translator_bag_interface import TranslatorBagInterface

__all__ = ["InMemoryProvider"]


class InMemoryProvider(ProviderInterface):
    """Holds what is written to it and hands it back on a read, as a remote service would.

    ``messages`` is the service's state: by locale, then by domain — an ICU domain under its
    ``+intl-icu`` name — then by message id. A test seeds it and reads it back. Not final: a
    test subclasses it to make one call fail or hang.
    """

    __slots__: tuple[str, ...] = ("_name", "messages")

    def __init__(self, name: str = "default") -> None:
        """Start empty, named ``memory://<name>``."""
        self._name: str = name
        self.messages: dict[str, dict[str, dict[str, str]]] = {}

    @override
    def __str__(self) -> str:
        return f"memory://{self._name}"

    @override
    async def write(self, translator_bag: TranslatorBagInterface) -> None:
        for catalogue in translator_bag.get_catalogues():
            locale = catalogue.get_locale()
            held = self.messages.get(locale, {})
            for bucket, other, messages in _buckets(catalogue):
                for message_id in messages:
                    _ = held.get(other, {}).pop(message_id, None)
                if messages:
                    held = self.messages.setdefault(locale, held)
                    held.setdefault(bucket, {}).update(messages)

    @override
    async def read(self, domains: Sequence[str], locales: Sequence[str]) -> TranslatorBag:
        bag = TranslatorBag()
        for locale in locales:
            held = self.messages.get(locale, {})
            bag.add_catalogue(
                MessageCatalogue(
                    locale,
                    {
                        bucket: messages
                        for bucket, messages in held.items()
                        if messages and bucket.removesuffix(INTL_DOMAIN_SUFFIX) in domains
                    },
                )
            )
        return bag

    @override
    async def delete(self, translator_bag: TranslatorBagInterface) -> None:
        for catalogue in translator_bag.get_catalogues():
            held = self.messages.get(catalogue.get_locale(), {})
            for bucket, other, messages in _buckets(catalogue):
                for message_id in messages:
                    _ = held.get(bucket, {}).pop(message_id, None)
                    _ = held.get(other, {}).pop(message_id, None)


def _buckets(
    catalogue: MessageCatalogueInterface,
) -> Iterator[tuple[str, str, dict[str, str]]]:
    """Yield, per domain, its ICU then its plain messages, each with the other bucket's name."""
    for domain in catalogue.get_domains():
        intl_domain = domain + INTL_DOMAIN_SUFFIX
        intl = catalogue.all(intl_domain)
        yield intl_domain, domain, intl
        plain = {key: text for key, text in catalogue.all(domain).items() if key not in intl}
        yield domain, intl_domain, plain
