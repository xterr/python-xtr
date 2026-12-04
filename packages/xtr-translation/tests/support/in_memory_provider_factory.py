"""The factory of the in-memory provider, so it runs through the provider-factory suite."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_translation.exception import UnsupportedSchemeError
from xtr_translation.provider import AbstractProviderFactory

from .in_memory_provider import InMemoryProvider

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_translation.provider import Dsn, ProviderInterface

__all__ = ["InMemoryProviderFactory"]


@final
class InMemoryProviderFactory(AbstractProviderFactory):
    """Builds an :class:`InMemoryProvider` for a ``memory://<name>`` DSN."""

    __slots__ = ()

    @override
    def create(self, dsn: Dsn) -> ProviderInterface:
        """Build an empty provider named after the DSN's host.

        Raises:
            UnsupportedSchemeError: If the scheme is not ``memory``.
        """
        if dsn.scheme == "memory":
            return InMemoryProvider(dsn.host)
        raise UnsupportedSchemeError(dsn.scheme, "memory", self._get_supported_schemes())

    @override
    def _get_supported_schemes(self) -> Sequence[str]:
        return ("memory",)
