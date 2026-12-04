"""Builds the provider collection from the application's provider configuration."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_translation.exception import UnsupportedSchemeError

from .dsn import Dsn
from .filtering_provider import FilteringProvider
from .translation_provider_collection import TranslationProviderCollection

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    from .provider_factory_interface import ProviderFactoryInterface
    from .provider_interface import ProviderInterface
    from .translation_provider_config import TranslationProviderConfig

__all__ = ["TranslationProviderCollectionFactory"]


@final
class TranslationProviderCollectionFactory:
    """Turns each configured DSN into a provider, through the first factory serving its scheme."""

    __slots__ = ("_enabled_locales", "_factories")

    def __init__(
        self, factories: Iterable[ProviderFactoryInterface], enabled_locales: Sequence[str]
    ) -> None:
        """Build providers with ``factories``.

        Args:
            factories: The provider factories, asked in order.
            enabled_locales: The locales a provider holds when its configuration names none.
        """
        self._factories = tuple(factories)
        self._enabled_locales = tuple(enabled_locales)

    def from_config(
        self, config: Mapping[str, TranslationProviderConfig]
    ) -> TranslationProviderCollection:
        """Build a provider for each entry of ``config``, under the entry's name.

        Raises:
            InvalidArgumentError: If a DSN does not parse.
            UnsupportedSchemeError: If no factory serves a DSN's scheme.
            IncompleteDsnError: If a DSN lacks a part its provider needs.
        """
        return TranslationProviderCollection(
            {
                name: self.from_dsn_object(
                    Dsn(provider_config["dsn"]),
                    provider_config.get("locales") or self._enabled_locales,
                    provider_config.get("domains") or (),
                )
                for name, provider_config in config.items()
            }
        )

    def from_dsn_object(
        self, dsn: Dsn, locales: Sequence[str], domains: Sequence[str] = ()
    ) -> ProviderInterface:
        """Build the provider ``dsn`` describes, narrowed to ``locales`` and ``domains``.

        Raises:
            UnsupportedSchemeError: If no factory serves the DSN's scheme.
            IncompleteDsnError: If the DSN lacks a part its provider needs.
        """
        for factory in self._factories:
            if factory.supports(dsn):
                return FilteringProvider(factory.create(dsn), locales, domains)
        raise UnsupportedSchemeError(dsn.scheme)
