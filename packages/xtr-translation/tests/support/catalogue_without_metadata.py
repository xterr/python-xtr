"""A catalogue holding messages only, with no metadata about them or their domains."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, overload

from xtr_translation.message_catalogue import MessageCatalogue

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["CatalogueWithoutMetadata"]


@final
class CatalogueWithoutMetadata:
    """Answers the catalogue contract alone, by asking a catalogue it keeps."""

    def __init__(
        self, locale: str, messages: Mapping[str, Mapping[str, str]] | None = None
    ) -> None:
        self._inner = MessageCatalogue(locale, messages)

    def get_locale(self) -> str:
        return self._inner.get_locale()

    def get_domains(self) -> list[str]:
        return self._inner.get_domains()

    @overload
    def all(self, domain: None = None) -> dict[str, dict[str, str]]: ...

    @overload
    def all(self, domain: str) -> dict[str, str]: ...

    def all(self, domain: str | None = None) -> dict[str, dict[str, str]] | dict[str, str]:
        return self._inner.all() if domain is None else self._inner.all(domain)

    def set(
        self,
        id: str,  # noqa: A002 — the name the contract gives it.
        translation: str,
        domain: str = "messages",
    ) -> None:
        self._inner.set(id, translation, domain)

    def has(self, id: str, domain: str = "messages") -> bool:  # noqa: A002 — as above.
        return self._inner.has(id, domain)

    def defines(self, id: str, domain: str = "messages") -> bool:  # noqa: A002 — as above.
        return self._inner.defines(id, domain)

    def get(self, id: str, domain: str = "messages") -> str:  # noqa: A002 — as above.
        return self._inner.get(id, domain)

    def replace(self, messages: Mapping[str, str], domain: str = "messages") -> None:
        self._inner.replace(messages, domain)

    def add(self, messages: Mapping[str, str], domain: str = "messages") -> None:
        self._inner.add(messages, domain)

    def add_catalogue(self, catalogue: MessageCatalogueInterface) -> None:
        self._inner.add_catalogue(catalogue)

    def add_fallback_catalogue(self, catalogue: MessageCatalogueInterface) -> None:
        self._inner.add_fallback_catalogue(catalogue)

    def get_fallback_catalogue(self) -> MessageCatalogueInterface | None:
        return self._inner.get_fallback_catalogue()

    def get_resources(self) -> list[Path]:
        return self._inner.get_resources()

    def add_resource(self, resource: Path | None) -> None:
        self._inner.add_resource(resource)

    def is_cacheable(self) -> bool:
        return self._inner.is_cacheable()
