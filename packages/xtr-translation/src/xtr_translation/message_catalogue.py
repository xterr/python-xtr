"""The messages of one locale, kept in memory."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, overload, override

from .catalogue_metadata_aware_interface import CatalogueMetadataAwareInterface
from .exception import LogicError
from .message_catalogue_interface import INTL_DOMAIN_SUFFIX, MessageCatalogueInterface
from .metadata_aware_interface import MetadataAwareInterface

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

__all__ = ["MessageCatalogue"]

type _Store = dict[str, dict[str, object]]


@final
class MessageCatalogue(
    MessageCatalogueInterface, MetadataAwareInterface, CatalogueMetadataAwareInterface
):
    """A catalogue held in dictionaries, with metadata about its messages and its domains.

    Loaders fill one per file and the translator merges them into one per locale, chaining each
    to the catalogue of the locale it falls back on.

    Example:
        >>> catalogue = MessageCatalogue("fr", {"messages": {"hello": "Bonjour"}})
        >>> catalogue.add_fallback_catalogue(MessageCatalogue("en", {"messages": {"bye": "Bye"}}))
        >>> catalogue.get("hello"), catalogue.get("bye"), catalogue.get("other")
        ('Bonjour', 'Bye', 'other')
    """

    __slots__ = (
        "_cacheable",
        "_catalogue_metadata",
        "_fallback_catalogue",
        "_locale",
        "_messages",
        "_metadata",
        "_parent",
        "_resources",
    )

    def __init__(
        self, locale: str, messages: Mapping[str, Mapping[str, str]] | None = None
    ) -> None:
        """Hold ``messages`` for ``locale``.

        Args:
            locale: The locale the messages are written in.
            messages: Translations keyed by domain, then by message id; copied, so changing the
                mapping later leaves the catalogue as it was. A domain ending in
                :data:`~xtr_translation.message_catalogue_interface.INTL_DOMAIN_SUFFIX` holds
                ICU messages.
        """
        self._locale = locale
        self._messages: dict[str, dict[str, str]] = {
            domain: dict(translations) for domain, translations in (messages or {}).items()
        }
        self._metadata: _Store = {}
        self._catalogue_metadata: _Store = {}
        self._resources: dict[str, Path] = {}
        self._cacheable = True
        self._fallback_catalogue: MessageCatalogueInterface | None = None
        # The catalogue falling back on this one, told about every resource added to the chain
        # below it.
        self._parent: MessageCatalogue | None = None

    @override
    def get_locale(self) -> str:
        return self._locale

    @override
    def get_domains(self) -> list[str]:
        return list(
            dict.fromkeys(domain.removesuffix(INTL_DOMAIN_SUFFIX) for domain in self._messages)
        )

    @overload
    def all(self, domain: None = None) -> dict[str, dict[str, str]]: ...

    @overload
    def all(self, domain: str) -> dict[str, str]: ...

    @override
    def all(self, domain: str | None = None) -> dict[str, dict[str, str]] | dict[str, str]:
        if domain is not None:
            if domain.endswith(INTL_DOMAIN_SUFFIX):
                return dict(self._messages.get(domain, {}))
            return _union(
                self._messages.get(domain + INTL_DOMAIN_SUFFIX, {}), self._messages.get(domain, {})
            )
        everything: dict[str, dict[str, str]] = {}
        for name, translations in self._messages.items():
            if name.endswith(INTL_DOMAIN_SUFFIX):
                bare = name.removesuffix(INTL_DOMAIN_SUFFIX)
                everything[bare] = _union(translations, everything.get(bare, {}))
            else:
                everything[name] = _union(everything.get(name, {}), translations)
        return everything

    @override
    def set(
        self,
        id: str,
        translation: str,
        domain: str = "messages",
    ) -> None:
        self.add({id: translation}, domain)

    @override
    def has(
        self,
        id: str,
        domain: str = "messages",
    ) -> bool:
        if self.defines(id, domain):
            return True
        return self._fallback_catalogue is not None and self._fallback_catalogue.has(id, domain)

    @override
    def defines(
        self,
        id: str,
        domain: str = "messages",
    ) -> bool:
        return id in self._messages.get(domain, {}) or id in self._messages.get(
            domain + INTL_DOMAIN_SUFFIX, {}
        )

    @override
    def get(
        self,
        id: str,
        domain: str = "messages",
    ) -> str:
        for bucket in (domain + INTL_DOMAIN_SUFFIX, domain):
            translation = self._messages.get(bucket, {}).get(id)
            if translation is not None:
                return translation
        if self._fallback_catalogue is not None:
            return self._fallback_catalogue.get(id, domain)
        return id

    @override
    def replace(self, messages: Mapping[str, str], domain: str = "messages") -> None:
        _ = self._messages.pop(domain, None)
        _ = self._messages.pop(domain + INTL_DOMAIN_SUFFIX, None)
        self.add(messages, domain)

    @override
    def add(self, messages: Mapping[str, str], domain: str = "messages") -> None:
        alternate = (
            domain.removesuffix(INTL_DOMAIN_SUFFIX)
            if domain.endswith(INTL_DOMAIN_SUFFIX)
            else domain + INTL_DOMAIN_SUFFIX
        )
        other_bucket = self._messages.get(alternate)
        for message_id, translation in messages.items():
            if other_bucket is not None:
                _ = other_bucket.pop(message_id, None)
            self._messages.setdefault(domain, {})[message_id] = translation
        if other_bucket == {}:
            del self._messages[alternate]

    @override
    def add_catalogue(self, catalogue: MessageCatalogueInterface) -> None:
        if catalogue.get_locale() != self._locale:
            raise LogicError(
                f'Cannot add a catalogue for locale "{catalogue.get_locale()}" as the current '
                f'locale for this catalogue is "{self._locale}".'
            )
        for domain, translations in catalogue.all().items():
            icu = catalogue.all(domain + INTL_DOMAIN_SUFFIX)
            if icu:
                self.add(icu, domain + INTL_DOMAIN_SUFFIX)
            self.add({key: value for key, value in translations.items() if key not in icu}, domain)
        self._take_resources_of(catalogue)
        # Both interfaces promise every domain's metadata, keyed by domain then key, for "", "".
        if isinstance(catalogue, MetadataAwareInterface):
            everything = cast("Mapping[str, Mapping[str, object]]", catalogue.get_metadata("", ""))
            _merge(self._metadata, everything)
        if isinstance(catalogue, CatalogueMetadataAwareInterface):
            everything = cast(
                "Mapping[str, Mapping[str, object]]", catalogue.get_catalogue_metadata("", "")
            )
            _merge(self._catalogue_metadata, everything)

    @override
    def add_fallback_catalogue(self, catalogue: MessageCatalogueInterface) -> None:
        circular = LogicError(
            "Circular reference detected when adding a fallback catalogue for locale "
            f'"{catalogue.get_locale()}".'
        )
        link = catalogue.get_fallback_catalogue()
        while link is not None:
            if link.get_locale() == self._locale:
                raise circular
            link = link.get_fallback_catalogue()
        # Checked before anything changes, so a refused catalogue leaves the chain untouched.
        chain: list[MessageCatalogue] = []
        current: MessageCatalogue | None = self
        while current is not None:
            if current.get_locale() == catalogue.get_locale():
                raise circular
            chain.append(current)
            # The link between the catalogues of one chain is this class's own business.
            current = current._parent  # noqa: SLF001
        for member in chain:
            member._take_resources_of(catalogue)  # noqa: SLF001 — see above.
        if isinstance(catalogue, MessageCatalogue):
            catalogue._parent = self  # noqa: SLF001 — see above.
        self._fallback_catalogue = catalogue

    @override
    def get_fallback_catalogue(self) -> MessageCatalogueInterface | None:
        return self._fallback_catalogue

    @override
    def get_resources(self) -> list[Path]:
        return list(self._resources.values())

    @override
    def add_resource(self, resource: Path | None) -> None:
        if resource is None:
            self._cacheable = False
            return
        self._resources[str(resource)] = resource

    @override
    def is_cacheable(self) -> bool:
        return self._cacheable

    @override
    def get_metadata(self, key: str = "", domain: str = "messages") -> object:
        icu = self._metadata.get(domain + INTL_DOMAIN_SUFFIX) if domain else None
        if icu is not None:
            if not key:
                return dict(icu)
            value = icu.get(key)
            if value is not None:
                return value
        return _read(self._metadata, key, domain)

    @override
    def set_metadata(self, key: str, value: object, domain: str = "messages") -> None:
        self._metadata.setdefault(domain, {})[key] = value

    @override
    def delete_metadata(self, key: str = "", domain: str = "messages") -> None:
        _delete(self._metadata, key, domain)

    @override
    def get_catalogue_metadata(self, key: str = "", domain: str = "messages") -> object:
        return _read(self._catalogue_metadata, key, domain)

    @override
    def set_catalogue_metadata(self, key: str, value: object, domain: str = "messages") -> None:
        self._catalogue_metadata.setdefault(domain, {})[key] = value

    @override
    def delete_catalogue_metadata(self, key: str = "", domain: str = "messages") -> None:
        _delete(self._catalogue_metadata, key, domain)

    def _take_resources_of(self, catalogue: MessageCatalogueInterface) -> None:
        """Record ``catalogue``'s resources as this one's, its uncacheability included."""
        for resource in catalogue.get_resources():
            self.add_resource(resource)
        if not catalogue.is_cacheable():
            self.add_resource(None)


def _union(first: Mapping[str, str], second: Mapping[str, str]) -> dict[str, str]:
    """Return ``first`` followed by the entries of ``second`` whose keys it lacks."""
    merged = dict(first)
    for key, value in second.items():
        _ = merged.setdefault(key, value)
    return merged


def _read(store: _Store, key: str, domain: str) -> object:
    """Read metadata: ``""`` as domain means every domain, ``""`` as key the whole domain."""
    if not domain:
        return {name: dict(entries) for name, entries in store.items()}
    entries = store.get(domain)
    if entries is None:
        return None
    if not key:
        return dict(entries)
    return entries.get(key)


def _delete(store: _Store, key: str, domain: str) -> None:
    """Delete metadata: ``""`` as domain means every domain, ``""`` as key the whole domain."""
    if not domain:
        store.clear()
    elif not key:
        _ = store.pop(domain, None)
    elif domain in store:
        _ = store[domain].pop(key, None)


def _merge(store: _Store, everything: Mapping[str, Mapping[str, object]]) -> None:
    """Write every key of every domain of ``everything`` into ``store``, replacing old values."""
    for domain, entries in everything.items():
        store.setdefault(domain, {}).update(entries)
