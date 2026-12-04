"""A provider narrowed to the locales and domains configured for it."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .provider_interface import ProviderInterface

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_translation.translator_bag import TranslatorBag
    from xtr_translation.translator_bag_interface import TranslatorBagInterface

__all__ = ["FilteringProvider"]


@final
class FilteringProvider(ProviderInterface):
    """Wraps a provider so a read asks it only for what that provider is configured to hold.

    The application enables some locales and domains; one provider may serve only part of
    them. A read keeps, of the locales and domains asked for, those configured here — every
    domain asked for when no domain is configured. A write or a delete goes through unchanged.
    """

    __slots__ = ("_domains", "_locales", "_provider")

    def __init__(
        self, provider: ProviderInterface, locales: Sequence[str], domains: Sequence[str] = ()
    ) -> None:
        """Narrow ``provider`` to ``locales`` and ``domains``.

        Args:
            provider: The provider reached through this one.
            locales: The locales the provider holds.
            domains: The domains the provider holds; empty for any.
        """
        self._provider = provider
        self._locales = tuple(locales)
        self._domains = tuple(domains)

    @property
    def locales(self) -> tuple[str, ...]:
        """The locales the provider holds."""
        return self._locales

    @property
    def domains(self) -> tuple[str, ...]:
        """The domains the provider holds; empty for any."""
        return self._domains

    @override
    def __str__(self) -> str:
        return str(self._provider)

    @override
    async def write(self, translator_bag: TranslatorBagInterface) -> None:
        await self._provider.write(translator_bag)

    @override
    async def read(self, domains: Sequence[str], locales: Sequence[str]) -> TranslatorBag:
        if self._domains:
            domains = [domain for domain in self._domains if domain in domains]
        locales = [locale for locale in self._locales if locale in locales]
        return await self._provider.read(domains, locales)

    @override
    async def delete(self, translator_bag: TranslatorBagInterface) -> None:
        await self._provider.delete(translator_bag)
