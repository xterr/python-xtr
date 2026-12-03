"""What builds a provider from a DSN."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from .dsn import Dsn
    from .provider_interface import ProviderInterface

__all__ = ["ProviderFactoryInterface"]


@runtime_checkable
class ProviderFactoryInterface(Protocol):
    """Builds the provider a DSN describes, for the schemes it serves."""

    def create(self, dsn: Dsn) -> ProviderInterface:
        """Build the provider ``dsn`` describes.

        Args:
            dsn: The provider's DSN.

        Raises:
            UnsupportedSchemeError: If this factory does not serve the DSN's scheme.
            IncompleteDsnError: If the DSN lacks a part the provider needs.
        """
        ...

    def supports(self, dsn: Dsn) -> bool:
        """Tell whether this factory serves the scheme of ``dsn``."""
        ...
