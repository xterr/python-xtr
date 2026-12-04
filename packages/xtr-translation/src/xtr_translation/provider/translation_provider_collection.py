"""The configured providers, by name."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_translation.exception import InvalidArgumentError

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from .provider_interface import ProviderInterface

__all__ = ["TranslationProviderCollection"]


@final
class TranslationProviderCollection:
    """The providers an application configured, each under its name, in configuration order."""

    __slots__ = ("_providers",)

    def __init__(
        self, providers: Mapping[str, ProviderInterface] | Iterable[tuple[str, ProviderInterface]]
    ) -> None:
        """Hold ``providers``.

        Args:
            providers: The providers by name, as a mapping or as ``(name, provider)`` pairs.
        """
        self._providers: dict[str, ProviderInterface] = dict(providers)

    @override
    def __str__(self) -> str:
        return f"[{','.join(self._providers)}]"

    def has(self, name: str) -> bool:
        """Tell whether a provider is configured under ``name``."""
        return name in self._providers

    def get(self, name: str) -> ProviderInterface:
        """Return the provider configured under ``name``.

        Raises:
            InvalidArgumentError: If none is, naming those that are.
        """
        try:
            return self._providers[name]
        except KeyError:
            raise InvalidArgumentError(
                f'Provider "{name}" not found. Available: "{self}".'
            ) from None

    def keys(self) -> list[str]:
        """Return the names of the providers, in configuration order."""
        return list(self._providers)
